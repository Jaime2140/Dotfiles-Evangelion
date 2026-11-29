#!/bin/sh

directory="$(dirname -- "$(readlink -f -- "$0")")"
exec env EVA_ROFI_ORIGINAL_PRELOAD="${LD_PRELOAD-}" \
    LD_PRELOAD="libgtk4-layer-shell.so.0${LD_PRELOAD:+:$LD_PRELOAD}" \
    /usr/bin/python "$directory/../../rofi-launcher.py" "$directory/launcher.rasi"
