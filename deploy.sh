#!/bin/bash
set -euo pipefail

if (( EUID == 0 )); then
    printf 'Ejecuta este script con tu usuario normal. Usará sudo para los cambios del sistema.\n' >&2
    exit 1
fi

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
config="$HOME/.config"
temas="$config/themes"
tema_sddm=/usr/share/sddm/themes/eva
config_sddm=/etc/sddm.conf.d/90-eva.conf
apps=(fastfetch kitty qt5ct qt6ct rofi swaync waybar wlogout)

necesarios=(
    hypr/hyprland.lua hypr/autostart.lua hypr/keybinds.lua hypr/windowrules.lua
    cambiar_tema.sh iconos-tema.py selector-temas.py transicion-tema.py
    themes/btop-tema.sh themes/rofi-launcher.py themes/rofi-launcher.rasi themes/waybar-panel.css
    themes/swaync-sonido.sh themes/wlogout-responsivo.py
    themes/Eva01/Eva01.png themes/Eva02/Eva02.jpg
    sddm-theme/eva/Main.qml sddm-theme/eva/theme.conf
)
for tema in Eva01 Eva02; do
    dir="themes/$tema"
    necesarios+=(
        "$dir/colors.conf" "$dir/hyprpaper.conf" "$dir/background.jpg"
        "$dir/fastfetch/$tema.gif" "$dir/fastfetch/config.jsonc"
        "$dir/btop/EVA-Dotfiles.theme" "$dir/kitty/kitty.conf"
        "$dir/qt5ct/qt5ct.conf" "$dir/qt5ct/colors/$tema.conf"
        "$dir/qt6ct/qt6ct.conf" "$dir/qt6ct/colors/$tema.conf"
        "$dir/rofi/launcher.sh" "$dir/rofi/launcher.rasi" "$dir/rofi/clipboard.sh"
        "$dir/swaync/config.json" "$dir/swaync/style.css" "$dir/swaync/notification.ogg"
        "$dir/swaync/icons/panal.svg" "$dir/swaync/icons/panal-activo.svg"
        "$dir/waybar/config.jsonc" "$dir/waybar/style.css" "$dir/waybar/panel.css"
        "$dir/wlogout/layout" "$dir/wlogout/style.css" "gtk-theme/$tema/gtk-4.0/gtk.css"
    )
done
for ruta in "${necesarios[@]}"; do
    if [[ ! -r "$REPO_DIR/$ruta" ]]; then
        printf 'Falta un archivo del repositorio: %s\n' "$ruta" >&2
        exit 1
    fi
done

paquetes=(
    base-devel git rsync hyprland hyprpaper waybar swaync rofi kitty zsh fastfetch btop
    qt5ct qt6ct qt6-declarative qt6-svg gtk4-layer-shell python-gobject python-cairo python-pillow
    ttf-jetbrains-mono-nerd papirus-icon-theme gsettings-desktop-schemas grim
    cliphist wl-clipboard wl-clip-persist hyprlock hyprshot brightnessctl nautilus blueman
    network-manager-applet polkit-kde-agent gnome-keyring libpulse wireplumber
    xdg-desktop-portal-hyprland xdg-desktop-portal-gtk xorg-server
)
# Conserva un proveedor existente como sddm-git o PulseAudio.
if ! pacman -T sddm >/dev/null; then paquetes+=(sddm); fi
if ! pacman -T pulse-native-provider >/dev/null; then paquetes+=(pipewire-pulse); fi
if ! command -v librewolf >/dev/null; then paquetes+=(librewolf); fi
if ! command -v code >/dev/null; then paquetes+=(code); fi

sudo pacman -S --needed "${paquetes[@]}"

temporal="$(mktemp -d -t eva-deploy.XXXXXXXX)"
trap 'rm -rf -- "$temporal"' EXIT

if ! command -v yay >/dev/null; then
    git clone --depth 1 https://aur.archlinux.org/yay.git "$temporal/yay"
    (cd "$temporal/yay" && makepkg -si)
fi

aur=(catppuccin-cursors-mocha)
if ! command -v wlogout >/dev/null; then aur+=(wlogout); fi
yay -S --needed "${aur[@]}"

estado="$HOME/.local/state/eva-deploy"
mkdir -p "$estado"
respaldo="$(mktemp -d "$estado/respaldo.XXXXXXXX")"
printf 'Se guardarán los archivos sustituidos en %s\n' "$respaldo"

respaldar() {
    local destino="$1" relativo
    if [[ -e "$destino" || -L "$destino" ]]; then
        relativo="${destino#"$HOME"/}"
        mkdir -p "$respaldo/usuario/$(dirname "$relativo")"
        mv -T -- "$destino" "$respaldo/usuario/$relativo"
    fi
}

copiar_config() {
    local origen="$1" destino="$2" relativo
    shift 2
    relativo="${destino#"$HOME"/}"
    if [[ -L "$destino" || (-e "$destino" && ! -d "$destino") ]]; then
        respaldar "$destino"
    fi
    mkdir -p "$destino"
    rsync -a --backup --backup-dir="$respaldo/copia/$relativo" "$@" "$origen/" "$destino/"
}

enlazar() {
    local origen="$1" destino="$2"
    if [[ -L "$destino" && "$(readlink -f -- "$destino")" == "$(readlink -f -- "$origen")" ]]; then
        return
    fi
    respaldar "$destino"
    ln -s -- "$origen" "$destino"
}

actualizar_ini() {
    local destino="$1" seccion="$2"
    shift 2
    /usr/bin/python - "$destino" "$seccion" "$temporal/config.ini" "$@" <<'PY'
from configparser import ConfigParser
from pathlib import Path
import sys

source, section, output, *options = sys.argv[1:]
config = ConfigParser(interpolation=None, strict=False)
config.optionxform = str
config.read(source, encoding="utf-8")
if not config.has_section(section):
    config.add_section(section)
for option in options:
    key, value = option.split("=", 1)
    config.set(section, key, value)
with Path(output).open("w", encoding="utf-8") as handle:
    config.write(handle, space_around_delimiters=False)
PY
    if cmp -s -- "$temporal/config.ini" "$destino"; then
        return
    fi
    respaldar "$destino"
    install -Dm644 "$temporal/config.ini" "$destino"
}

tema_activo=Eva01
paleta_actual="$(readlink -f "$config/hypr/colors.conf" || true)"
if [[ "$paleta_actual" == "$temas/Eva02/colors.conf" || "$paleta_actual" == "$REPO_DIR/themes/Eva02/colors.conf" ]]; then
    tema_activo=Eva02
fi

copiar_config "$REPO_DIR/hypr" "$config/hypr" --exclude=/colors.conf --exclude=/hyprpaper.conf
copiar_config "$REPO_DIR/themes" "$temas"
copiar_config "$REPO_DIR/gtk-theme" "$HOME/.themes"

iconos_eva01="$(/usr/bin/python "$REPO_DIR/iconos-tema.py" violet)"
iconos_eva02="$(/usr/bin/python "$REPO_DIR/iconos-tema.py" red)"
for tema in Eva01 Eva02; do
    if [[ "$tema" == Eva01 ]]; then iconos="$iconos_eva01"; else iconos="$iconos_eva02"; fi
    for app in qt5ct qt6ct; do
        actualizar_ini "$temas/$tema/$app/$app.conf" Appearance \
            "color_scheme_path=$config/$app/colors/$tema.conf" "icon_theme=$iconos"
    done
done

if [[ "$tema_activo" == Eva01 ]]; then
    cursor=catppuccin-mocha-mauve-cursors
    iconos="$iconos_eva01"
else
    cursor=catppuccin-mocha-red-cursors
    iconos="$iconos_eva02"
fi

for app in "${apps[@]}"; do
    case "$app" in
        fastfetch|kitty) origen="$REPO_DIR/themes/$tema_activo/$app" ;;
        *) origen="$temas/$tema_activo/$app" ;;
    esac
    enlazar "$origen" "$config/$app"
done

enlazar "$temas/$tema_activo/colors.conf" "$config/hypr/colors.conf"
enlazar "$temas/$tema_activo/hyprpaper.conf" "$config/hypr/hyprpaper.conf"

config_btop="$config/btop/btop.conf"
if [[ -e "$config_btop" || -L "$config_btop" ]]; then
    mkdir -p "$respaldo/copia/.config/btop"
    cp -a -- "$config_btop" "$respaldo/copia/.config/btop/"
fi
XDG_CONFIG_HOME="$config" sh "$temas/btop-tema.sh" "$tema_activo"

mkdir -p "$config/gtk-4.0"
enlazar "$HOME/.themes/$tema_activo/gtk-4.0/gtk.css" "$config/gtk-4.0/gtk.css"
enlazar "$HOME/.themes/$tema_activo/gtk-4.0/assets" "$config/gtk-4.0/assets"
for version in 3.0 4.0; do
    actualizar_ini "$config/gtk-$version/settings.ini" Settings \
        "gtk-theme-name=$tema_activo" "gtk-icon-theme-name=$iconos" \
        'gtk-font-name=JetBrainsMono Nerd Font 11' \
        "gtk-cursor-theme-name=$cursor" 'gtk-application-prefer-dark-theme=1'
done
actualizar_ini "$HOME/.icons/default/index.theme" 'Icon Theme' "Inherits=$cursor"

if [[ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ]]; then
    gsettings set org.gnome.desktop.interface gtk-theme "$tema_activo"
    gsettings set org.gnome.desktop.interface icon-theme "$iconos"
    gsettings set org.gnome.desktop.interface cursor-theme "$cursor"
    gsettings set org.gnome.desktop.interface color-scheme prefer-dark
fi

if [[ ! -e "$HOME/.zshrc" && ! -L "$HOME/.zshrc" ]]; then
    cat > "$HOME/.zshrc" <<'ZSH'
# Muestra el logo y los datos del sistema al abrir Kitty.
if [[ -n "${KITTY_WINDOW_ID:-}" ]] && command -v fastfetch >/dev/null; then
    fastfetch
fi
ZSH
fi

sudo install -d -m 0755 "$tema_sddm" "$(dirname "$config_sddm")"
if sudo test -e "$tema_sddm/assets/background.jpg"; then
    mkdir -p "$respaldo/sistema"
    sudo cp -a -- "$tema_sddm/assets/background.jpg" "$respaldo/sistema/background-sddm.jpg"
fi
sudo rsync -a --chown=root:root --backup --backup-dir="$respaldo/sistema/sddm-eva" \
    "$REPO_DIR/sddm-theme/eva/" "$tema_sddm/"
# El cambiador solo necesita escribir la imagen, los demás archivos quedan bajo root.
sudo install -m 0644 -o "$(id -u)" -g "$(id -g)" \
    "$temas/$tema_activo/background.jpg" "$tema_sddm/assets/background.jpg"

printf '[Theme]\nCurrent=eva\n' > "$temporal/sddm.conf"
if ! cmp -s -- "$temporal/sddm.conf" "$config_sddm"; then
    if sudo test -e "$config_sddm"; then
        mkdir -p "$respaldo/sistema"
        sudo cp -a -- "$config_sddm" "$respaldo/sistema/"
    fi
    sudo install -m 0644 "$temporal/sddm.conf" "$config_sddm"
fi

printf 'Despliegue completado. Tema inicial: %s.\n' "$tema_activo"
printf 'El respaldo está en %s.\n' "$respaldo"
