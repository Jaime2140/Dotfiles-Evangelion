"""Selector de temas para Hyprland. Imprime el nombre elegido al cerrar."""

import re
import sys
from pathlib import Path

import gi
from PIL import Image, ImageOps

gi.require_version("Gdk", "4.0")
gi.require_version("Gtk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gdk, GLib, Gtk, Gtk4LayerShell

PREVIEW_WIDTH = 304
PREVIEW_HEIGHT = 171


def wallpaper_texture(theme):
    config = theme / "hyprpaper.conf"
    if config.is_file():
        paths = re.findall(r"^\s*path\s*=\s*(.+)$", config.read_text(), re.MULTILINE)
    else:
        paths = []

    for name in [*paths, str(theme / "background.jpg")]:
        path = Path(name.strip().strip('"')).expanduser()
        if not path.is_absolute():
            path = theme / path
        try:
            with Image.open(path) as image:
                preview = ImageOps.exif_transpose(image).convert("RGBA")
                preview.thumbnail((PREVIEW_WIDTH, PREVIEW_HEIGHT), Image.Resampling.LANCZOS)
                width, height = preview.size
                return Gdk.MemoryTexture.new(
                    width, height, Gdk.MemoryFormat.R8G8B8A8,
                    GLib.Bytes.new(preview.tobytes()), width * 4,
                )
        except OSError:
            continue
    return None


def install_style(display, active):
    if active == "Eva02":
        panel, card, accent, text = "#150909", "#2b1111", "#d62828", "#f2e6e6"
    else:
        panel, card, accent, text = "#1d1230", "#3e2473", "#76ff03", "#e0e0e0"
    css = f"""
    window.theme-selector {{
        background: {panel};
        color: {text};
        border: 1px solid {accent};
        border-radius: 0;
        font-family: "JetBrainsMono Nerd Font", monospace;
    }}
    .theme-selector .title {{ font-size: 18px; font-weight: bold; }}
    .theme-selector button.theme-card {{
        background: {card};
        color: {text};
        border: 1px solid {card};
        border-radius: 0;
        padding: 8px;
        box-shadow: none;
        outline: none;
    }}
    .theme-selector button.theme-card:focus, .theme-selector button.theme-card:hover {{
        border-color: {accent};
    }}
    .theme-selector .active-label {{ font-size: 11px; font-weight: bold; }}
    .theme-selector .theme-name {{ font-weight: bold; }}
    """
    provider = Gtk.CssProvider()
    provider.load_from_data(css.encode())
    Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)


def main(themes_dir):
    themes = sorted(path for path in themes_dir.iterdir() if path.is_dir())
    if not themes:
        sys.exit(f"No hay temas en {themes_dir}")
    rofi = (themes_dir.parent / "rofi").resolve()
    active_index = next((i for i, theme in enumerate(themes) if rofi == (theme / "rofi").resolve()), None)

    display = Gdk.Display.get_default()
    if display is None:
        sys.exit("No se pudo abrir el selector de temas: no hay sesión gráfica.")
    install_style(display, themes[active_index].name if active_index is not None else "")

    window = Gtk.Window(title="Temas de escritorio", decorated=False, resizable=False)
    window.add_css_class("theme-selector")
    if Gtk4LayerShell.is_supported():
        Gtk4LayerShell.init_for_window(window)
        Gtk4LayerShell.set_layer(window, Gtk4LayerShell.Layer.OVERLAY)
        Gtk4LayerShell.set_namespace(window, "eva-theme-selector")
        Gtk4LayerShell.set_keyboard_mode(window, Gtk4LayerShell.KeyboardMode.EXCLUSIVE)
        Gtk4LayerShell.set_anchor(window, Gtk4LayerShell.Edge.BOTTOM, True)
        Gtk4LayerShell.set_margin(window, Gtk4LayerShell.Edge.BOTTOM, 42)

    layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
    for side in ("top", "bottom", "start", "end"):
        getattr(layout, f"set_margin_{side}")(16)
    window.set_child(layout)

    title = Gtk.Label(label="Temas de escritorio", xalign=0)
    title.add_css_class("title")
    layout.append(title)

    grid = Gtk.Grid(column_spacing=12, row_spacing=12, column_homogeneous=True)
    scroll = Gtk.ScrolledWindow(
        hscrollbar_policy=Gtk.PolicyType.NEVER,
        propagate_natural_width=True,
        propagate_natural_height=True,
        max_content_height=440,
    )
    scroll.set_child(grid)
    layout.append(scroll)
    columns = min(2, len(themes))
    buttons = []

    def choose(_button, name):
        # Deja que el compositor reciba un fotograma transparente antes de capturar.
        window.set_sensitive(False)
        window.set_opacity(0)

        def finish():
            print(name)
            window.close()
            return GLib.SOURCE_REMOVE

        GLib.timeout_add(75, finish)

    for index, theme in enumerate(themes):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        texture = wallpaper_texture(theme)
        if texture is None:
            preview = Gtk.Label(label="Sin vista previa")
        else:
            preview = Gtk.Picture.new_for_paintable(texture)
            preview.set_content_fit(Gtk.ContentFit.CONTAIN)
        preview.set_size_request(PREVIEW_WIDTH, PREVIEW_HEIGHT)
        card.append(preview)

        caption = Gtk.Box(spacing=8)
        name = Gtk.Label(label=theme.name, xalign=0, hexpand=True)
        name.add_css_class("theme-name")
        caption.append(name)
        if index == active_index:
            badge = Gtk.Label(label="ACTIVO")
            badge.add_css_class("active-label")
            caption.append(badge)
        card.append(caption)

        button = Gtk.Button(child=card)
        button.add_css_class("theme-card")
        button.set_cursor_from_name("pointer")
        button.update_property([Gtk.AccessibleProperty.LABEL], [theme.name])
        button.connect("clicked", choose, theme.name)
        grid.attach(button, index % columns, index // columns, 1, 1)
        buttons.append(button)

    def on_key(_controller, key, _code, _modifiers):
        if key == Gdk.KEY_Escape:
            window.close()
            return True
        focused = window.get_focus()
        if key in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and focused in buttons:
            focused.emit("clicked")
            return True
        offsets = {Gdk.KEY_Left: -1, Gdk.KEY_Right: 1, Gdk.KEY_Up: -columns, Gdk.KEY_Down: columns}
        if key in offsets:
            index = buttons.index(focused) if focused in buttons else 0
            buttons[(index + offsets[key]) % len(buttons)].grab_focus()
            return True
        return False

    keys = Gtk.EventControllerKey()
    keys.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
    keys.connect("key-pressed", on_key)
    window.add_controller(keys)
    loop = GLib.MainLoop()

    def on_close(_window):
        loop.quit()
        return False

    window.connect("close-request", on_close)
    window.present()
    buttons[active_index if active_index is not None else 0].grab_focus()
    loop.run()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
