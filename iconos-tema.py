"""Crea una variante local de Papirus con las carpetas de un color."""

import os
import sys
from pathlib import Path

PAPIRUS = Path("/usr/share/icons/Papirus-Dark")
SIZES = (22, 24, 32, 48, 64)


def prepare(color, data_home):
    name = f"Papirus-Eva-{color}"
    theme = data_home / "icons" / name
    index = theme / "index.theme"
    if index.is_file():
        return name

    directories = []
    for size in SIZES:
        relative = f"{size}x{size}/places"
        source = PAPIRUS / relative
        icons = [
            icon for prefix in ("folder", "user")
            for icon in source.glob(f"{prefix}-{color}*.svg")
            if icon.is_file() and not icon.is_symlink()
        ]
        if not icons:
            continue
        directories.append((size, relative))
        destination = theme / relative
        destination.mkdir(parents=True, exist_ok=True)
        for icon in icons:
            link = destination / icon.name.replace(f"-{color}", "", 1)
            try:
                link.symlink_to(icon)
            except FileExistsError:
                pass

    if not directories:
        return "Papirus-Dark"

    listing = ",".join(relative for _, relative in directories)
    content = f"[Icon Theme]\nName={name}\nInherits=Papirus-Dark\nDirectories={listing}\n"
    for size, relative in directories:
        content += f"\n[{relative}]\nSize={size}\nType=Fixed\nContext=Places\n"
    index.write_text(content)
    return name


if __name__ == "__main__":
    data_home = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    print(prepare(sys.argv[1], data_home))
