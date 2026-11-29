#!/bin/sh

entrada="$(cliphist list | rofi -dmenu -display-columns 2 -p "Portapapeles" \
    -theme "$HOME/.config/rofi/Eva01.rasi" -theme-str '
        mainbox { spacing: 12px; padding: 18px 24px; }
        inputbar { margin: 0px; }
        listview { columns: 1; spacing: 8px; }
        entry { placeholder: "Buscar en el historial…"; }
        element { orientation: horizontal; children: [ element-text ]; padding: 8px 12px; }
        element-text { horizontal-align: 0; }
    ')" || exit 0
[ -n "$entrada" ] || exit 0
printf '%s\n' "$entrada" | cliphist decode | wl-copy
