"""Local file operations for the GTK application."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from neutral import COLORS, create_neutral

HOME = Path.home()
THEMES = HOME / ".config/themes"
GTK = HOME / ".themes"
SETTINGS = HOME / ".config/taller-temas/settings.json"
PRESETS = {"Eva01": ("20113d", "3e2473", "76ff03", "8a5ef0", "e0e0e0"),
           "Eva02": ("1a0f0f", "4a1c1c", "d62828", "ff8800", "f2e6e6")}
ROLES = ("fondo", "superficie", "acento", "marco", "texto")
TEXT_EXTENSIONS = {".css", ".conf", ".json", ".jsonc", ".rasi", ".sh", ".txt", ".svg", ".theme"}
SDDM = Path("/usr/share/sddm/themes/eva")

# Each row identifies the format, file and setting to read and write.
FIELDS = {
    "kitty": [("line", "kitty/kitty.conf", k) for k in (
        "font_family", "font_size", "background_opacity", "cursor_shape", "shell", "background", "foreground", "cursor")],
    "qt5": [("ini", "qt5ct/qt5ct.conf", k) for k in ("style", "icon_theme", "general", "fixed")],
    "qt6": [("ini", "qt6ct/qt6ct.conf", k) for k in ("style", "icon_theme", "general", "fixed")],
    "waybar": [("json", "waybar/config.jsonc", k) for k in ("position", "height", "spacing", "modules-left", "modules-center", "modules-right")]
              + [("define", "waybar/style.css", k) for k in ("panel", "accent", "text")],
    "rofi": [("rasi", "rofi/config.rasi", k) for k in ("font", "icon-theme")],
    "swaync": [("css", "swaync/style.css", k) for k in ("--cc-bg", "--accent", "--font-size-body")],
    "wlogout": [("css", "wlogout/style.css", k) for k in ("font-family", "font-size")],
    "btop": [("btop", "btop/EVA-Dotfiles.theme", k) for k in ("main_bg", "main_fg", "hi_fg")],
    "fastfetch": [("json", "fastfetch/config.jsonc", k) for k in ("source",)],
    "sddm": [("ini", "sddm-theme.conf", k) for k in (
        "fontFamily", "fontSize", "autoColor", "use24HourClock", "primaryColor", "accentColor", "backgroundColor", "textColor")],
}

def load(path):
    return json.loads(path.read_text()) if path.is_file() else {}

def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        tmp = Path(temp.name)
        temp.write(data.encode() if isinstance(data, str) else data)
    try:
        tmp.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o644)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)

def metadata(theme):
    return load(theme / ".taller-temas.json")

def repo():
    return Path(load(SETTINGS).get("repo", os.getenv("EVA_DOTFILES", str(HOME / "dotfiles")))).expanduser()

def create(name, base):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{1,31}", name) or base not in (*PRESETS, "neutral"):
        raise ValueError("Usa de 2 a 32 letras, números, guiones o guiones bajos.")
    target, gtk = THEMES / name, GTK / name
    if any(p.exists() or p.is_symlink() for p in (target, gtk)):
        raise ValueError("Ya existe un tema con ese nombre.")
    THEMES.mkdir(parents=True, exist_ok=True)
    GTK.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".taller-", dir=THEMES) as temporary:
        stage = Path(temporary)
        theme, gtk_copy = stage / name, stage / "gtk"
        if base == "neutral":
            theme.mkdir()
            create_neutral(theme, gtk_copy, HOME, name)
        else:
            theme = shutil.copytree(repo() / "themes" / base, stage / name, ignore=shutil.ignore_patterns("original"))
            gtk_copy = shutil.copytree(repo() / "gtk-theme" / base, stage / "gtk")
            for root in (theme, gtk_copy):
                for file in root.rglob("*"):
                    if not file.is_file() or file.suffix not in TEXT_EXTENSIONS | {".rasi"} and file.name != "index.theme":
                        continue
                    data = file.read_text()
                    changed = data.replace(base, name)
                    if changed != data:
                        atomic(file, changed)
                for file in list(root.rglob("*")):
                    if file.is_file() and base in file.name:
                        file.rename(file.with_name(file.name.replace(base, name)))
            for version in ("qt5ct", "qt6ct"):
                config = theme / version / (version + ".conf")
                text = config.read_text()
                atomic(config, re.sub(r"(?m)^color_scheme_path=.*$", f"color_scheme_path={HOME}/.config/{version}/colors/{name}.conf", text))
        atomic(theme / ".taller-temas.json", json.dumps({"base": base, "managed": True}))
        # Publish only complete copies.
        shutil.move(str(gtk_copy), str(gtk))
        try:
            theme.rename(target)
        except OSError:
            shutil.rmtree(gtk)
            raise

def pattern(kind, key):
    k = re.escape(key)
    formats = {
        "line": rf"^([ \t]*{k}[ \t]+)([^\r\n]+)",
        "ini": rf"^([ \t]*{k}[ \t]*=)[ \t]*([^\r\n]+)",
        "json": rf'("{k}"\s*:\s*)(null|\[[^\]]*\]|"(?:\\.|[^"\\])*"|\d+)',
        "define": rf"^([ \t]*@define-color[ \t]+{k}[ \t]+)([^;]+)",
        "css": rf"^([ \t]*{k}[ \t]*:[ \t]*)([^;\n]+)",
        "rasi": rf'^([ \t]*{k}[ \t]*:[ \t]*)("[^"\n]*")',
        "btop": rf'^([ \t]*theme\[{k}\][ \t]*=[ \t]*)("[^"\n]*")',
    }
    return re.compile(formats[kind], re.MULTILINE)

def component_path(theme, file):
    if theme.name in PRESETS and file.split("/", 1)[0] in ("kitty", "fastfetch"):
        source = repo() / "themes" / theme.name / file
        if source.is_file():
            return source
    return theme / file


def content(theme, file):
    path = component_path(theme, file)
    if file == "sddm-theme.conf" and not path.exists():
        if metadata(theme).get("base") == "neutral":
            _, surface, accent, border, foreground = COLORS
            return (f"[General]\nbackground=assets/background.jpg\n"
                    f"primaryColor=#{border}\naccentColor=#{accent}\n"
                    f"backgroundColor=#{surface}\ntextColor=#{foreground}\n"
                    "autoColor=false\nuse24HourClock=true\nfontFamily=Sans Serif\nfontSize=12\n")
        return (repo() / "sddm-theme/eva/theme.conf").read_text()
    return path.read_text()

def field_values(theme, section):
    result = []
    for kind, file, key in FIELDS[section]:
        matches = list(pattern(kind, key).finditer(content(theme, file)))
        match = (matches[-1] if key == "source" else matches[0]) if matches else None
        value = match[2].strip() if match else ""
        if kind in ("json", "rasi", "btop") and value.startswith('"'):
            value = json.loads(value)
        elif kind == "json" and value.startswith("["):
            value = ", ".join(json.loads(value))
        result.append(value.replace("\n", " "))
    return result

def field_write(theme, section, values):
    updates = {}
    for (kind, file, key), value in zip(FIELDS[section], values, strict=True):
        if not value.strip() and not key.startswith("modules-"):
            continue
        if "\n" in value or "\r" in value:
            raise ValueError("Cada ajuste debe ocupar una sola línea.")
        text = updates.get(file)
        if text is None:
            text = content(theme, file)
        pat = pattern(kind, key)
        if kind == "json":
            if key.startswith("modules-"):
                value = json.dumps([part.strip() for part in value.split(",") if part.strip()])
            elif key == "position":
                if value not in ("top", "bottom", "left", "right"):
                    raise ValueError("Posición válida: top, bottom, left o right.")
                value = json.dumps(value)
            elif key == "source":
                value = json.dumps(value, ensure_ascii=False)
            else:
                value = str(int(value))
        elif key == "background_opacity" and not 0 <= float(value) <= 1:
            raise ValueError("La opacidad de Kitty debe estar entre 0 y 1.")
        elif key == "cursor_shape" and value not in ("block", "beam", "underline"):
            raise ValueError("Forma de cursor válida: block, beam o underline.")
        elif key in ("autoColor", "use24HourClock") and value not in ("true", "false"):
            raise ValueError("Usa true o false.")
        elif key in ("font_size", "fontSize") and not 0 < float(value) <= 100:
            raise ValueError("El tamaño de fuente debe ser mayor que 0 y hasta 100.")
        elif kind in ("rasi", "btop"):
            value = json.dumps(value, ensure_ascii=False)
        matches = list(pat.finditer(text))
        if matches:
            match = matches[-1] if key == "source" else matches[0]
            text = text[:match.start()] + match[1] + value + text[match.end():]
        elif kind == "json" and key.startswith("modules-"):
            text = text.replace("{", "{\n    " + json.dumps(key) + ": " + value + ",", 1)
        else:
            raise ValueError(f"No se encontró {key} en {file}. Puedes editarlo desde Archivos.")
        updates[file] = text
    if section == "rofi" and values[0].strip():
        launcher = "rofi/launcher.rasi"
        text = content(theme, launcher)
        marker = "/* Fuente del lanzador · Taller EVA */"
        text = text.partition(marker)[0].rstrip()
        updates[launcher] = text + "\n\n" + marker + "\n* { font: " + json.dumps(values[0], ensure_ascii=False) + "; }\n"
    for file, text in updates.items():
        atomic(component_path(theme, file), text)

def gtk_values(theme):
    defaults = palette(theme)
    path = GTK / theme.name / "gtk-4.0/gtk.css"
    text = path.read_text() if path.is_file() else ""
    result = []
    for name, default in zip(("window-bg", "window-fg", "accent", "font"),
                             (defaults[0], defaults[4], defaults[2], "sans-serif"), strict=True):
        match = re.search(rf"/\* Taller EVA {name}: (.*?) \*/", text)
        result.append(match[1] if match else default)
    return result


def save_gtk(theme, values):
    bg, fg, accent, font = (value.strip() for value in values)
    if any(not re.fullmatch(r"#[0-9a-fA-F]{6}", color) for color in (bg, fg, accent)):
        raise ValueError("Usa colores hexadecimales de seis dígitos.")
    if not re.fullmatch(r"[\w .-]{1,100}", font):
        raise ValueError("Escribe una familia tipográfica válida.")
    tags = zip(("window-bg", "window-fg", "accent", "font"), (bg, fg, accent, font), strict=True)
    settings = "\n".join(f"/* Taller EVA {key}: {value} */" for key, value in tags)
    font_css = font if font in ("sans-serif", "serif", "monospace") else json.dumps(font, ensure_ascii=False)
    paths = [GTK / theme.name / f"gtk-{version}.0/gtk.css" for version in (3, 4)]
    updates = {}
    for path in paths:
        source = path.read_text()
        source = re.sub(r"\n/\* Taller EVA inicio \*/.*?/\* Taller EVA fin \*/\n?", "", source, flags=re.S)
        rules = f"""
/* Taller EVA inicio */
{settings}
@define-color theme_bg_color {bg};
@define-color theme_fg_color {fg};
@define-color theme_selected_bg_color {accent};
@define-color window_bg_color {bg};
@define-color window_fg_color {fg};
@define-color accent_bg_color {accent};
@define-color accent_color {accent};
window {{ background-color: {bg}; color: {fg}; font-family: {font_css}; }}
/* Taller EVA fin */
"""
        updates[path] = source.rstrip() + "\n" + rules
    for path, source in updates.items():
        atomic(path, source)


def palette(theme, values=None):
    data = metadata(theme)
    base = data.get("base", theme.name)
    colors = COLORS if base == "neutral" else PRESETS.get(base, PRESETS["Eva01"])
    defaults = dict(zip(ROLES, ("#" + color for color in colors), strict=True))
    old = defaults | data.get("palette", {})
    if values is None:
        return list(old.values())
    new = dict(zip(ROLES, values, strict=True))
    if any(not re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in values):
        raise ValueError("Usa colores hexadecimales de seis dígitos.")
    swaps = {old[k][1:].lower(): new[k][1:].lower() for k in ROLES}
    folders = [theme, GTK / theme.name]
    if theme.name in PRESETS:
        folders.extend(repo() / "themes" / theme.name / app for app in ("kitty", "fastfetch"))
    for folder in folders:
        for file in folder.rglob("*"):
            if not file.is_file() or file.is_symlink() or file.suffix not in TEXT_EXTENSIONS:
                continue
            original = file.read_text()
            changed = re.sub(r"(?i)(#|(?<=rgb\()|(?<=rgba\())([a-f0-9]{6})([a-f0-9]{2})?(?![a-f0-9])",
                             lambda m: m[1] + swaps.get(m[2].lower(), m[2]) + (m[3] or ""), original)
            if changed != original:
                atomic(file, changed)
    atomic(theme / ".taller-temas.json", json.dumps(data | {"base": base, "palette": new}))

def save_image(theme, role, source):
    from PIL import Image, ImageOps
    from io import BytesIO

    filenames = {
        "desktop": "wallpaper.jpg",
        "sddm": "sddm-background.jpg",
        "avatar": "sddm-avatar.jpg",
    }
    target = theme / filenames[role]
    with Image.open(source) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        if role == "avatar":
            image = ImageOps.fit(image, (512, 512), Image.Resampling.LANCZOS)
        output = BytesIO()
        image.save(output, "JPEG", quality=94)
    atomic(target, output.getvalue())
    if role == "desktop":
        path = theme / "hyprpaper.conf"
        atomic(path, re.sub(r"(?m)^([ \t]*path[ \t]*=).*$",
                            lambda m: m[1] + " " + str(target), path.read_text()))


def apply_sddm_avatar(theme):
    source = theme / "sddm-avatar.jpg"
    if not source.is_file():
        source = repo() / "sddm-theme/eva/assets/avatar.jpg"
        if not source.is_file():
            return
    destination = SDDM / "assets/avatar.jpg"
    if not destination.parent.is_dir():
        if (theme / "sddm-avatar.jpg").is_file():
            raise ValueError("El escritorio cambió, pero falta el tema EVA de SDDM.")
        return

    image = source.read_bytes()
    if destination.is_file() and destination.read_bytes() == image:
        return
    try:
        if destination.is_file():
            # The installed asset may belong to the user even if its folder belongs to root.
            destination.write_bytes(image)
        else:
            atomic(destination, image)
    except PermissionError:
        try:
            subprocess.run(["pkexec", "/usr/bin/install", "-m", "0644", str(source), str(destination)],
                           check=True, timeout=90)
        except (OSError, subprocess.SubprocessError) as error:
            raise ValueError("El escritorio cambió, pero SDDM no pudo actualizar la foto de perfil.") from error


def apply(theme):
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        raise ValueError("Abre Taller EVA desde tu sesión de Hyprland para aplicar el tema.")
    apps = ("fastfetch", "kitty", "qt5ct", "qt6ct", "rofi", "swaync", "waybar", "wlogout")
    for app in apps:
        if not (theme / app).is_dir():
            raise ValueError(f"El tema no contiene el componente {app}.")
        live = THEMES.parent / app
        if live.exists() and not live.is_symlink():
            raise ValueError(f"{live} es una configuración independiente. Muévela a un respaldo antes de aplicar.")
    # Open a real file instead of a pipe descendants could keep open after Bash exits.
    state = HOME / ".local/state/taller-temas"
    state.mkdir(parents=True, exist_ok=True)
    with (state / "aplicar.log").open("w") as log:
        subprocess.run(["bash", str(repo() / "cambiar_tema.sh"), "--aplicar", theme.name],
                       stdin=subprocess.DEVNULL, stdout=log, stderr=log, check=True, timeout=75)
    if (THEMES.parent / "hypr/colors.conf").resolve() != (theme / "colors.conf").resolve():
        raise ValueError("Hyprland no enlazó el tema. Consulta ~/.local/state/taller-temas/aplicar.log.")
    background = theme / "sddm-background.jpg"
    if background.is_file():
        try:
            shutil.copyfile(background, SDDM / "assets/background.jpg")
        except OSError as error:
            raise ValueError(f"El escritorio cambió. SDDM no pudo copiar su imagen: {error}") from error
    apply_sddm_avatar(theme)
    conf = theme / "sddm-theme.conf"
    if conf.is_file():
        subprocess.run(["pkexec", "/usr/bin/install", "-m", "0644", str(conf), str(SDDM / "theme.conf")],
                       check=True, timeout=90)

def main(args):
    command, *args = args
    if command == "repo":
        print(repo())
        return
    if command == "set-repo":
        folder = Path(args[0])
        if not (folder / "cambiar_tema.sh").is_file() or not (folder / "themes/Eva01").is_dir():
            raise ValueError("Elige la carpeta de los dotfiles EVA.")
        SETTINGS.parent.mkdir(parents=True, exist_ok=True)
        atomic(SETTINGS, json.dumps({"repo": str(folder)}))
        return
    name, *args = args
    if name.startswith(".") or "/" in name:
        raise ValueError("Nombre de tema inválido.")
    theme = THEMES / name
    if command == "create":
        create(name, args[0])
        return
    if not theme.is_dir() or theme.is_symlink() or not (theme / "colors.conf").is_file():
        raise ValueError("No se encontró el tema instalado.")
    if command == "base":
        print(metadata(theme).get("base", name))
    elif command == "get":
        readers = {"general": palette, "gtk": gtk_values}
        reader = readers.get(args[0])
        print("\n".join(reader(theme) if reader else field_values(theme, args[0])))
    elif command == "save":
        if args[0] == "general":
            palette(theme, args[1:])
        elif args[0] == "gtk":
            save_gtk(theme, args[1:])
        else:
            field_write(theme, args[0], args[1:])
    elif command == "image":
        save_image(theme, *args)
    elif command == "reset-avatar":
        (theme / "sddm-avatar.jpg").unlink(missing_ok=True)
    elif command == "apply":
        apply(theme)
    elif command == "delete":
        if name in PRESETS or not metadata(theme).get("managed"):
            raise ValueError("Solo puedes eliminar temas creados desde Taller EVA.")
        if (THEMES.parent / "hypr/colors.conf").resolve() == (theme / "colors.conf").resolve():
            raise ValueError("Aplica otro tema antes de eliminar el que está en uso.")
        shutil.rmtree(theme)
        gtk = GTK / name
        if gtk.is_dir() and not gtk.is_symlink():
            shutil.rmtree(gtk)

if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
