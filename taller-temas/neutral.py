"""Starter files for an independent neutral Hyprland theme."""
import json

COLORS = ("18212d", "253345", "83b8ff", "4e79b0", "e7eef8")


def write(root, name, text, executable=False):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")
    if executable:
        path.chmod(0o755)


def json_file(root, name, data):
    write(root, name, json.dumps(data, indent=4, ensure_ascii=False))


def create_neutral(root, gtk, home, name):
    from PIL import Image, ImageDraw

    bg, surface, accent, border, text = COLORS
    art = Image.new("RGB", (1280, 720), "#" + bg)
    draw = ImageDraw.Draw(art)
    draw.polygon([(400, 720), (1280, 80), (1280, 720)], fill="#" + surface)
    draw.polygon([(750, 720), (1280, 370), (1280, 720)], fill="#324964")
    draw.line([(450, 720), (1280, 115)], fill="#" + border, width=3)
    art.save(root / "wallpaper.jpg", quality=92)
    art.save(root / "background.jpg", quality=92)
    write(root, "colors.conf", f"general {{\n    col.active_border = rgb({border}) rgb({accent}) 90deg\n    col.inactive_border = rgba({surface}aa)\n}}")
    write(root, "hyprpaper.conf",
          f"wallpaper {{\n    monitor =\n    path = {home}/.config/themes/{name}/wallpaper.jpg\n    fit_mode = cover\n}}")
    write(root, "kitty/kitty.conf", f"""font_family monospace
font_size 12
background_opacity 1
cursor_shape block
shell .
background #{bg}
foreground #{text}
cursor #{accent}""")
    roles = [text, surface, "35465c", "2c3c50", "0e1620", "415670", text, text,
             text, bg, bg, text, accent, bg, accent, accent, bg, surface, text, text, text, text]
    for version in ("qt5ct", "qt6ct"):
        write(root, f"{version}/{version}.conf", f"""[Appearance]
color_scheme_path={home}/.config/{version}/colors/{name}.conf
custom_palette=true
icon_theme=Papirus-Dark
style=Fusion
[Fonts]
general="Sans Serif,11,-1,5,50,0,0,0,0,0"
fixed="Monospace,11,-1,5,50,0,0,0,0,0" """)
        colors = ", ".join("#" + color for color in roles)
        write(root, f"{version}/colors/{name}.conf",
              "[ColorScheme]\n" + "\n".join(f"{group}_colors={colors}" for group in ("active", "inactive", "disabled")))
    json_file(root, "waybar/config.jsonc", {
        "position": "top", "height": 34, "spacing": 8,
        "modules-left": ["hyprland/workspaces", "hyprland/window"], "modules-center": ["clock"],
        "modules-right": ["pulseaudio", "network", "battery", "tray"],
    })
    write(root, "waybar/style.css", f"""@define-color panel #{bg};
@define-color accent #{accent};
@define-color text #{text};
* {{ font-size: 13px; }}
window#waybar {{ background: @panel; color: @text; }}
#workspaces button {{ color: @text; padding: 0 7px; }}
#workspaces button.active {{ color: @accent; }}
#clock, #pulseaudio, #network, #battery, #tray {{ padding: 0 7px; }}""")
    write(root, "rofi/config.rasi", """configuration {
    show-icons: true;
    icon-theme: "Papirus-Dark";
}
* {
    font: "Sans 12";
}""")
    write(root, "rofi/launcher.rasi", f"""window {{ width: 42%; background-color: #{bg}; }}
mainbox {{ padding: 16px; spacing: 8px; }}
listview {{ lines: 8; }}
element {{ padding: 8px; text-color: #{text}; }}
element selected {{ background-color: #{surface}; text-color: #{accent}; }}
element-text {{ text-color: inherit; background-color: transparent; }}
inputbar {{ padding: 8px; text-color: #{text}; }}
entry {{ text-color: #{text}; }}""")
    write(root, "rofi/launcher.sh", '#!/bin/sh\nexec rofi -show drun -theme "$HOME/.config/rofi/launcher.rasi"', True)
    write(root, "rofi/clipboard.sh", """#!/bin/sh
item=$(cliphist list | rofi -dmenu -p Portapapeles -theme "$HOME/.config/rofi/launcher.rasi") || exit
printf '%s\\n' "$item" | cliphist decode | wl-copy""", True)
    json_file(root, "swaync/config.json", {"positionX": "right", "positionY": "top", "control-center-width": 380,
                                          "widgets": ["title", "dnd", "notifications"]})
    write(root, "swaync/style.css", f""":root {{
    --cc-bg: #{bg};
    --accent: #{accent};
    --font-size-body: 13px;
}}
.control-center {{ background: var(--cc-bg); color: #{text}; }}
.notification {{ background: #{surface}; color: #{text}; border-bottom: 1px solid var(--accent); }}
.notification-content .body {{ font-size: var(--font-size-body); }}""")
    actions = [("lock", "hyprlock", "Bloquear", "l"), ("logout", "hyprctl dispatch exit", "Cerrar sesión", "e"),
               ("suspend", "systemctl suspend", "Suspender", "s"), ("reboot", "systemctl reboot", "Reiniciar", "r"),
               ("shutdown", "systemctl poweroff", "Apagar", "p")]
    write(root, "wlogout/layout", "\n".join(json.dumps(dict(label=key, action=cmd, text=label, keybind=bind))
                                            for key, cmd, label, bind in actions))
    write(root, "wlogout/style.css", f"""* {{
    font-family: sans-serif;
    font-size: 16px;
}}
window {{ background: #{bg}; }}
button {{ color: #{text}; background: #{surface}; margin: 5px; }}
button:hover, button:focus {{ color: #{accent}; border-color: #{accent}; }}""")
    write(root, "btop/EVA-Dotfiles.theme",
          f'theme[main_bg]="#{bg}"\ntheme[main_fg]="#{text}"\ntheme[hi_fg]="#{accent}"')
    json_file(root, "fastfetch/config.jsonc", {"logo": {"type": "auto", "source": "arch"}, "modules": ["title", "os", "kernel", "uptime", "shell", "cpu", "memory"]})
    write(gtk, "index.theme", f"[Desktop Entry]\nType=X-GNOME-Metatheme\nName={name}\n[X-GNOME-Metatheme]\nGtkTheme={name}\nIconTheme=Papirus-Dark")
    for version in (3, 4):
        write(gtk, f"gtk-{version}.0/gtk.css", f"""@define-color window_bg_color #{bg};
@define-color window_fg_color #{text};
@define-color accent_bg_color #{accent};
window {{ background-color: #{bg}; color: #{text}; }}
headerbar {{ background-color: #{surface}; color: #{text}; }}
button.suggested-action {{ background-color: #{accent}; color: #{bg}; }}""")
        (gtk / f"gtk-{version}.0/assets").mkdir()
