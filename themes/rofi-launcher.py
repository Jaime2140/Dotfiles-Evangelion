"""Ajusta el lanzador al área lógica de la pantalla enfocada."""

import fcntl
import json
import os
import subprocess
import sys


def hyprctl_json(command):
    try:
        return json.loads(subprocess.check_output(
            ["hyprctl", "-j", command], timeout=0.5, stderr=subprocess.DEVNULL,
        ))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def focused_monitor():
    return next((m for m in hyprctl_json("monitors") or [] if m.get("focused")), None)


def logical_size(monitor):
    width, height = monitor["width"], monitor["height"]
    if monitor.get("transform", 0) % 2:
        width, height = height, width
    scale = monitor.get("scale") or 1
    return width / scale, height / scale


def scale_for_monitor(monitor):
    width, height = logical_size(monitor)
    left, top, right, bottom = monitor.get("reserved", (0, 0, 0, 0))
    ideal = max(1.0, min(width / 1366, height / 768, 1.65))
    return min(ideal, (width - left - right) / 704, (height - top - bottom) / 468)


def set_rofi_launcher(enabled):
    try:
        subprocess.run(
            ["hyprctl", "eval", f'require("windowrules").set_rofi_launcher({str(enabled).lower()})'],
            timeout=0.5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        pass


def run_with_backdrop(command, monitor_name):
    original_renderer = os.environ.get("GSK_RENDERER")
    os.environ["GSK_RENDERER"] = "cairo"
    import cairo
    import gi

    gi.require_version("Gdk", "4.0")
    gi.require_version("Gtk", "4.0")
    gi.require_version("Gtk4LayerShell", "1.0")
    from gi.repository import Gdk, Gio, GLib, Gtk, Gtk4LayerShell

    display = Gdk.Display.get_default()
    def restore_renderer():
        if original_renderer is None:
            os.environ.pop("GSK_RENDERER", None)
        else:
            os.environ["GSK_RENDERER"] = original_renderer

    if display is None or not Gtk4LayerShell.is_supported():
        restore_renderer()
        os.execvp(command[0], command)

    monitor = next((item for item in display.get_monitors()
                    if item.get_connector() == monitor_name), None)
    if monitor is None:
        restore_renderer()
        os.execvp(command[0], command)

    style = Gtk.CssProvider()
    style.load_from_data(
        b"window.rofi-backdrop { background: transparent; border: none; box-shadow: none; }"
        b".rofi-backdrop-fill { background: rgba(0, 0, 0, 0.02); backdrop-filter: blur(20px); }"
    )
    Gtk.StyleContext.add_provider_for_display(display, style, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
    window = Gtk.Window(decorated=False)
    window.add_css_class("rofi-backdrop")
    # The child renders the blur region GTK sends to the Wayland compositor.
    fill = Gtk.Box()
    fill.add_css_class("rofi-backdrop-fill")
    window.set_child(fill)
    Gtk4LayerShell.init_for_window(window)
    Gtk4LayerShell.set_namespace(window, "eva-rofi-backdrop")
    Gtk4LayerShell.set_monitor(window, monitor)
    Gtk4LayerShell.set_layer(window, Gtk4LayerShell.Layer.OVERLAY)
    Gtk4LayerShell.set_exclusive_zone(window, 0)
    for edge in (Gtk4LayerShell.Edge.LEFT, Gtk4LayerShell.Edge.RIGHT,
                 Gtk4LayerShell.Edge.TOP, Gtk4LayerShell.Edge.BOTTOM):
        Gtk4LayerShell.set_anchor(window, edge, True)
    window.connect("realize", lambda widget: widget.get_surface().set_input_region(cairo.Region()))

    loop = GLib.MainLoop()
    status = 1

    def on_exit(process, result):
        nonlocal status
        process.wait_finish(result)
        if process.get_if_exited():
            status = process.get_exit_status()
        loop.quit()

    def start_rofi():
        restore_renderer()
        try:
            process = Gio.Subprocess.new(command, Gio.SubprocessFlags.NONE)
        except GLib.Error as error:
            print(error.message, file=sys.stderr)
            loop.quit()
        else:
            process.wait_async(None, on_exit)
        return GLib.SOURCE_REMOVE

    def after_layout(_widget, _clock):
        # Map the fixed layer first so Rofi opens above it.
        GLib.idle_add(start_rofi)
        return GLib.SOURCE_REMOVE

    set_rofi_launcher(True)
    try:
        window.add_tick_callback(after_layout)
        window.present()
        loop.run()
    finally:
        window.destroy()
        set_rofi_launcher(False)
    return status


def theme_override(scale):
    def px(size):
        return f"{max(1, round(size * scale))}px"

    def font(size):
        return f'"JetBrainsMono Nerd Font Propo {max(8, round(size * scale))}"'

    return f"""
        * {{ font: {font(13)}; }}
        window {{ width: {px(680)}; }}
        mainbox {{ padding: {px(16)}; spacing: {px(14)}; }}
        inputbar {{ padding: {px(10)} {px(13)}; spacing: {px(11)}; }}
        listview {{ spacing: {px(10)}; }}
        element {{ padding: {px(12)} {px(8)} {px(9)}; spacing: {px(8)}; }}
        element-icon {{ size: {px(60)}; }}
        element-text {{ font: {font(11)}; }}
    """


def main(theme):
    command = ["rofi", "-show", "drun", "-theme", theme]
    monitor = focused_monitor()
    if monitor:
        command += ["-m", monitor["name"]]
        scale = scale_for_monitor(monitor)
        if scale != 1:
            command += ["-theme-str", theme_override(scale)]
        runtime = os.environ.get("XDG_RUNTIME_DIR")
        if runtime:
            try:
                lock = open(os.path.join(runtime, "eva-rofi-launcher.lock"), "w")
            except OSError:
                os.execvp(command[0], command)
            with lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    return 1
                return run_with_backdrop(command, monitor["name"])
    os.execvp(command[0], command)


if __name__ == "__main__":
    if original_preload := os.environ.pop("EVA_ROFI_ORIGINAL_PRELOAD", ""):
        os.environ["LD_PRELOAD"] = original_preload
    else:
        os.environ.pop("LD_PRELOAD", None)
    sys.exit(main(sys.argv[1]))
