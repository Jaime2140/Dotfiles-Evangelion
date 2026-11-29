#!/bin/sh

estado="$(timeout 1s swaync-client -D -sw 2>/dev/null)" || exit 0
[ "$estado" = false ] || exit 0

paplay "${XDG_CONFIG_HOME:-$HOME/.config}/swaync/notification.ogg" >/dev/null 2>&1 || true
