#!/bin/sh
set -eu
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if ! command -v cc >/dev/null || ! command -v pkg-config >/dev/null ||
   ! pkg-config --exists 'libadwaita-1 >= 1.5' 'gtk4 >= 4.16' ||
   ! /usr/bin/python3 -c 'from PIL import Image' 2>/dev/null; then
    echo 'En Arch, instala las dependencias con: sudo pacman -S gcc pkgconf gtk4 libadwaita python-pillow' >&2
    exit 1
fi
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
cc -std=c17 -O2 "$src/taller.c" $(pkg-config --cflags --libs gtk4 libadwaita-1) -o "$temp/taller-eva"
app="$HOME/.local/share/taller-temas"
bin="$HOME/.local/bin"
desktop="$HOME/.local/share/applications"
install -Dm755 "$temp/taller-eva" "$app/taller-eva"
install -Dm644 "$src/theme_backend.py" "$app/theme_backend.py"
install -Dm644 "$src/neutral.py" "$app/neutral.py"
install -Dm755 "$src/launcher" "$bin/taller-temas-eva"
mkdir -p "$desktop"
sed "s|@EXEC@|\"$bin/taller-temas-eva\"|" "$src/taller-temas.desktop" > "$temp/taller-temas-eva.desktop"
install -m644 "$temp/taller-temas-eva.desktop" "$desktop/taller-temas-eva.desktop"
printf 'Taller EVA quedó instalado. Ábrelo desde el menú de aplicaciones.\n'
