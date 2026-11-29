#!/bin/bash

THEMES_DIR="$HOME/.config/themes"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ESPERAR_SELECTOR=false

if [ "${1:-}" = "--aplicar" ]; then
    TEMA="${2:-}"
    ANIMAR=false
elif [ -z "${1:-}" ]; then
    TEMA="$(LD_PRELOAD="libgtk4-layer-shell.so.0${LD_PRELOAD:+:$LD_PRELOAD}" \
        /usr/bin/python "$REPO_DIR/selector-temas.py" "$THEMES_DIR")" || exit "$?"
    [ -n "$TEMA" ] || exit 0
    ANIMAR=true
    ESPERAR_SELECTOR=true
else
    TEMA="$1"
    ANIMAR=true
fi

if [[ -z "$TEMA" || "$TEMA" = .* || "$TEMA" = */* || ! -f "$THEMES_DIR/$TEMA/colors.conf" ]]; then
    printf 'Tema no válido: %s\n' "$TEMA" >&2
    exit 1
fi

if "$ANIMAR" && [ "$(readlink -f "$HOME/.config/hypr/colors.conf")" != "$THEMES_DIR/$TEMA/colors.conf" ]; then
    if "$ESPERAR_SELECTOR"; then
        # Hyprland conserva el cuadro durante los 350 ms de layersOut/fadeLayers.
        sleep 0.45
    fi
    exec env EVA_THEME_ORIGINAL_PRELOAD="${LD_PRELOAD-}" \
        LD_PRELOAD="libgtk4-layer-shell.so.0${LD_PRELOAD:+:$LD_PRELOAD}" \
        /usr/bin/python "$REPO_DIR/transicion-tema.py" "$REPO_DIR/cambiar_tema.sh" "$TEMA"
fi

case "$TEMA" in
    *Eva02*) COLOR_ICONOS="red";    CURSOR="catppuccin-mocha-red-cursors" ;;
    *)       COLOR_ICONOS="violet"; CURSOR="catppuccin-mocha-mauve-cursors" ;;
esac

TEMA_ICONOS="$(/usr/bin/python "$REPO_DIR/iconos-tema.py" "$COLOR_ICONOS")" || TEMA_ICONOS=Papirus-Dark

apps_espejo=("fastfetch" "kitty" "qt5ct" "qt6ct" "rofi" "swaync" "waybar" "wlogout")
for app in "${apps_espejo[@]}"; do
    destino_tema="$THEMES_DIR/$TEMA/$app"
    case "$app" in
        fastfetch|kitty)
            # Los cambios de paleta y logo del repositorio se usan al instante.
            if [ -d "$REPO_DIR/themes/$TEMA/$app" ]; then
                destino_tema="$REPO_DIR/themes/$TEMA/$app"
            fi
            ;;
    esac
    rm -rf "$HOME/.config/$app"
    [ -d "$destino_tema" ] && ln -s "$destino_tema" "$HOME/.config/$app"
done

ln -sf "$THEMES_DIR/$TEMA/colors.conf" "$HOME/.config/hypr/colors.conf"
ln -sf "$THEMES_DIR/$TEMA/hyprpaper.conf" "$HOME/.config/hypr/hyprpaper.conf"
sh "$THEMES_DIR/btop-tema.sh" "$TEMA"

rm -f "$HOME/.config/gtk-4.0/gtk.css"
rm -rf "$HOME/.config/gtk-4.0/assets"
[ -f "$HOME/.themes/$TEMA/gtk-4.0/gtk.css" ] && ln -s "$HOME/.themes/$TEMA/gtk-4.0/gtk.css" "$HOME/.config/gtk-4.0/gtk.css"
[ -d "$HOME/.themes/$TEMA/gtk-4.0/assets" ] && ln -s "$HOME/.themes/$TEMA/gtk-4.0/assets" "$HOME/.config/gtk-4.0/assets"

for v in 3.0 4.0; do
    [ -f "$HOME/.config/gtk-$v/settings.ini" ] && sed -i \
        -e "s/^gtk-theme-name=.*/gtk-theme-name=$TEMA/" \
        -e "s/^gtk-icon-theme-name=.*/gtk-icon-theme-name=$TEMA_ICONOS/" \
        "$HOME/.config/gtk-$v/settings.ini"
done

gsettings set org.gnome.desktop.interface gtk-theme "$TEMA"
gsettings set org.gnome.desktop.interface icon-theme "$TEMA_ICONOS"
gsettings set org.gnome.desktop.interface cursor-theme "$CURSOR"
gsettings set org.gnome.desktop.interface color-scheme "prefer-dark"

hyprctl setcursor "$CURSOR" 24

hyprctl reload
# Reinicia la barra aunque el proceso anterior ya se haya cerrado.
pkill -TERM -u "$UID" -x waybar || true
WAYBAR_LOG=/dev/null
[ -n "${XDG_RUNTIME_DIR:-}" ] && WAYBAR_LOG="$XDG_RUNTIME_DIR/waybar-temas.log"
nohup waybar > "$WAYBAR_LOG" 2>&1 < /dev/null &
swaync-client -R -sw
swaync-client -rs -sw
killall hyprpaper && nohup hyprpaper -c "$HOME/.config/hypr/hyprpaper.conf" > /dev/null 2>&1 &
pkill -USR1 kitty
nautilus -q

IMG_SDDM_ORIGEN="$THEMES_DIR/$TEMA/background.jpg"
IMG_SDDM_DESTINO="/usr/share/sddm/themes/eva/assets/background.jpg"

if [ -f "$IMG_SDDM_ORIGEN" ]; then
    cp -f "$IMG_SDDM_ORIGEN" "$IMG_SDDM_DESTINO"
    
    chmod 644 "$IMG_SDDM_DESTINO"
fi

echo "[ OK ] Tema: $TEMA | Sistema actualizado."
