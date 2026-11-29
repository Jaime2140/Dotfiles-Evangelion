#!/bin/sh
set -e

command -v btop >/dev/null || exit 0

tema="${1:-Eva01}"
nombre="EVA-Dotfiles"
origen="$(dirname -- "$(readlink -f -- "$0")")/$tema/btop/$nombre.theme"
directorio="${XDG_CONFIG_HOME:-$HOME/.config}/btop"
config="$directorio/btop.conf"
enlace="$directorio/themes/$nombre.theme"

[ -r "$origen" ] || exit 0
if [ -e "$enlace" ] && [ ! -L "$enlace" ]; then
    printf 'Ya existe otra paleta de btop en %s\n' "$enlace" >&2
    exit 1
fi

mkdir -p "$directorio/themes"
ln -sfn -- "$origen" "$enlace"
if [ ! -f "$config" ]; then
    btop --default-config > "$config"
fi
if ! grep -q "^color_theme = \"$nombre\"$" "$config"; then
    if grep -q '^color_theme[[:space:]]*=' "$config"; then
        sed -i "s/^color_theme[[:space:]]*=.*/color_theme = \"$nombre\"/" "$config"
    else
        printf '\ncolor_theme = "%s"\n' "$nombre" >> "$config"
    fi
fi

pkill -H -USR2 -u "$(id -u)" -x btop || true
