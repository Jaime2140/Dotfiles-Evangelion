"""Revela el tema nuevo a través de una captura temporal del escritorio."""

import io
import json
import math
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

DURATION = 0.58
APPLY_TIMEOUT = 12
SURFACE_TIMEOUT = 4
ACCENTS = {"Eva01": (118, 255, 3), "Eva02": (214, 40, 40)}
THEME_LAYERS = {"waybar", "hyprpaper"}
HEX_HEIGHT = math.sqrt(3)
HEX_POINTS = ((1, 0), (0.5, HEX_HEIGHT / 2), (-0.5, HEX_HEIGHT / 2),
              (-1, 0), (-0.5, -HEX_HEIGHT / 2), (0.5, -HEX_HEIGHT / 2))
CELL_DURATION = 0.24


def capture(connector):
    """Grim entrega la captura en memoria, sin archivo ni portapapeles."""
    try:
        pixels = subprocess.check_output(
            ["grim", "-o", connector, "-t", "ppm", "-"],
            stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2,
        )
        with Image.open(io.BytesIO(pixels)) as image:
            width, height = image.size
            pixel_format = "BGRX" if sys.byteorder == "little" else "XRGB"
            buffer = bytearray(image.convert("RGB").tobytes("raw", pixel_format))
        return cairo.ImageSurface.create_for_data(buffer, cairo.FORMAT_RGB24, width, height, width * 4)
    except (OSError, subprocess.SubprocessError):
        return None


def set_cursor_invisible(invisible):
    value = "true" if invisible else "false"
    try:
        result = subprocess.check_output(
            ["hyprctl", "eval", f"hl.config({{ cursor = {{ invisible = {value} }} }})"],
            stderr=subprocess.DEVNULL, timeout=0.5,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return result.strip() == b"ok"


def capture_desktop(connectors):
    try:
        result = subprocess.check_output(
            ["hyprctl", "-j", "getoption", "cursor.invisible"],
            stderr=subprocess.DEVNULL, timeout=0.5,
        )
        invisible = json.loads(result)["bool"]
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        return None
    if type(invisible) is not bool:
        return None

    try:
        if not invisible:
            if not set_cursor_invisible(True):
                return None
            # Deja que Hyprland renderice sin cursor antes de pedir las capturas.
            time.sleep(0.05)
        with ThreadPoolExecutor(max_workers=len(connectors)) as pool:
            screenshots = list(pool.map(capture, connectors))
        return None if any(image is None for image in screenshots) else screenshots
    finally:
        if not invisible and not set_cursor_invisible(False) and not set_cursor_invisible(False):
            print("No se pudo restaurar la visibilidad del cursor.", file=sys.stderr)


@lru_cache(maxsize=8)
def honeycomb(width, height):
    radius = max(24, min(43, height / 21))
    row_height = HEX_HEIGHT * radius
    column_width = 1.5 * radius
    origin_x = width / 2
    origin_y = height - row_height / 2
    reach = math.hypot(origin_x + radius, origin_y + row_height / 2)
    columns = math.ceil((origin_x + radius) / column_width)
    rows = math.ceil(height / row_height)
    cells = []

    for column in range(-columns, columns + 1):
        x = origin_x + column * column_width
        if x + radius < 0 or x - radius > width:
            continue
        for row in range(-1, rows + 1):
            y = origin_y - row * row_height + (column % 2) * row_height / 2
            if y + row_height / 2 < 0 or y - row_height / 2 > height:
                continue
            distance = math.hypot(x - origin_x, y - origin_y)
            delay = (1 - CELL_DURATION) * min(1, distance / reach)
            cells.append((x, y, delay))
    return radius, cells


def hex_path(cr, x, y, radius):
    cr.move_to(x + radius, y)
    for dx, dy in HEX_POINTS[1:]:
        cr.line_to(x + radius * dx, y + radius * dy)
    cr.close_path()


def draw_reveal(cr, width, height, screenshot, progress, accent):
    if progress >= 1:
        return

    cr.save()
    cr.scale(width / screenshot.get_width(), height / screenshot.get_height())
    cr.set_source_surface(screenshot, 0, 0)
    cr.paint()
    cr.restore()

    if progress <= 0:
        return

    radius, cells = honeycomb(width, height)
    edges = []
    cr.save()
    cr.set_operator(cairo.OPERATOR_CLEAR)
    for x, y, delay in cells:
        phase = min(1, (progress - delay) / CELL_DURATION)
        if phase <= 0:
            continue
        scale = phase * phase * (3 - 2 * phase)
        opening = radius * scale
        hex_path(cr, x, y, opening)
        if phase < 1:
            opacity = min(1, phase / 0.20, (1 - phase) / 0.35)
            edges.append((x, y, opening, opacity))
    cr.fill()
    cr.restore()

    rgb = tuple(channel / 255 for channel in accent)
    cr.set_line_width(2)
    for x, y, opening, opacity in edges:
        hex_path(cr, x, y, opening)
        cr.set_source_rgba(*rgb, opacity)
        cr.stroke()


def visible_theme_layers(connectors):
    try:
        result = subprocess.check_output(
            ["hyprctl", "-j", "layers"], stderr=subprocess.DEVNULL, timeout=0.5,
        )
        outputs = json.loads(result)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None

    layers = {}
    for connector in connectors:
        for level in outputs.get(connector, {}).get("levels", {}).values():
            for surface in level:
                namespace = surface.get("namespace")
                if namespace in THEME_LAYERS and surface.get("w", 0) > 0 and surface.get("h", 0) > 0:
                    address = surface.get("address")
                    if address:
                        layers.setdefault((connector, namespace), set()).add((address, surface.get("pid")))
    return layers


def wait_for_new_layers(connectors, previous):
    deadline = time.monotonic() + SURFACE_TIMEOUT
    while time.monotonic() < deadline:
        current = visible_theme_layers(connectors)
        if current is not None and THEME_LAYERS <= {namespace for _, namespace in current} and all(
            current.get(key, set()) - addresses for key, addresses in previous.items()
        ):
            return True
        time.sleep(0.10)
    return False


def animate(command, theme):
    display = Gdk.Display.get_default()
    if display is None or not Gtk4LayerShell.is_supported():
        return None

    monitors = list(display.get_monitors())
    monitors = [(monitor, monitor.get_connector()) for monitor in monitors if monitor.get_connector()]
    if not monitors:
        return None

    connectors = [connector for _, connector in monitors]
    previous = visible_theme_layers(connectors)
    if previous is None:
        return None

    screenshots = capture_desktop(connectors)
    if screenshots is None:
        return None

    style = Gtk.CssProvider()
    style.load_from_data(b"window.theme-transition, .theme-transition drawingarea { background: transparent; box-shadow: none; border: none; }")
    Gtk.StyleContext.add_provider_for_display(display, style, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)

    progress = 0.0
    accent = ACCENTS.get(theme, ACCENTS["Eva01"])
    overlays = []
    for (monitor, _connector), screenshot in zip(monitors, screenshots):
        window = Gtk.Window(decorated=False)
        window.add_css_class("theme-transition")
        Gtk4LayerShell.init_for_window(window)
        Gtk4LayerShell.set_monitor(window, monitor)
        Gtk4LayerShell.set_namespace(window, "eva-theme-transition")
        Gtk4LayerShell.set_layer(window, Gtk4LayerShell.Layer.OVERLAY)
        Gtk4LayerShell.set_exclusive_zone(window, -1)
        for edge in (Gtk4LayerShell.Edge.LEFT, Gtk4LayerShell.Edge.RIGHT,
                     Gtk4LayerShell.Edge.TOP, Gtk4LayerShell.Edge.BOTTOM):
            Gtk4LayerShell.set_anchor(window, edge, True)
        window.connect("realize", lambda widget: widget.get_surface().set_input_region(cairo.Region()))
        area = Gtk.DrawingArea()
        area.set_draw_func(
            lambda _area, cr, width, height, image:
                draw_reveal(cr, width, height, image, progress, accent),
            screenshot,
        )
        window.set_child(area)
        window.present()
        overlays.append((window, area))

    loop = GLib.MainLoop()
    apply_process = None
    apply_at = time.monotonic() + 0.10
    reveal_at = None
    readiness = None

    def advance():
        nonlocal apply_process, reveal_at, progress, readiness
        now = time.monotonic()
        if apply_process is None:
            if now < apply_at:
                return GLib.SOURCE_CONTINUE
            try:
                apply_process = subprocess.Popen(command)
            except OSError:
                loop.quit()
                return GLib.SOURCE_REMOVE

        if reveal_at is None:
            status = apply_process.poll()
            if status is None and now - apply_at < APPLY_TIMEOUT:
                return GLib.SOURCE_CONTINUE
            if status != 0:
                loop.quit()
                return GLib.SOURCE_REMOVE
            if readiness is None:
                readiness = worker.submit(wait_for_new_layers, connectors, previous)
            if not readiness.done():
                return GLib.SOURCE_CONTINUE
            if not readiness.result():
                print("No se pudo confirmar que el fondo y la barra estén listos.", file=sys.stderr)
                loop.quit()
                return GLib.SOURCE_REMOVE
            reveal_at = now

        if reveal_at is not None and now >= reveal_at:
            progress = min(1.0, (now - reveal_at) / DURATION)
            if progress >= 1:
                loop.quit()
                return GLib.SOURCE_REMOVE
            for _window, area in overlays:
                area.queue_draw()
        return GLib.SOURCE_CONTINUE

    with ThreadPoolExecutor(max_workers=1) as worker:
        GLib.timeout_add(16, advance)
        loop.run()
    for window, _area in overlays:
        window.destroy()
    display.flush()
    return apply_process.wait() if apply_process is not None else None


def main(script, theme):
    # La biblioteca solo se precarga en este proceso GTK4. Waybar usa GTK3.
    original_preload = os.environ.pop("EVA_THEME_ORIGINAL_PRELOAD", None)
    if original_preload is not None:
        if original_preload:
            os.environ["LD_PRELOAD"] = original_preload
        else:
            os.environ.pop("LD_PRELOAD", None)
    command = ["/bin/bash", script, "--aplicar", theme]
    try:
        load_graphics()
    except (ImportError, ValueError):
        os.execv(command[0], command)
    status = animate(command, theme)
    if status is None:
        os.execv(command[0], command)
    return status


def load_graphics():
    global cairo, Image, Gdk, GLib, Gtk, Gtk4LayerShell

    import cairo
    import gi
    from PIL import Image

    gi.require_foreign("cairo")
    gi.require_version("Gdk", "4.0")
    gi.require_version("Gtk", "4.0")
    gi.require_version("Gtk4LayerShell", "1.0")
    from gi.repository import Gdk, GLib, Gtk, Gtk4LayerShell


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
