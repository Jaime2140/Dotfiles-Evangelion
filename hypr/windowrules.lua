---@module 'hl'

hl.window_rule({
    name  = "suppress-maximize-events",
    match = {
        class = ".*",
    },
    suppress_event = "maximize",
})

hl.window_rule({
    name  = "fix-xwayland-drags",
    match = {
        class = "^$",
        title = "^$",
        xwayland = true,
        float = true,
        fullscreen = false,
        pin = false,
    },
    no_focus = true,
})

hl.window_rule({
    name  = "float-nautilus",
    match = {
        class = "^(org.gnome.Nautilus)$",
    },
    float = true,
    center = true,
})

hl.window_rule({
    name = "size-nautilus",
    match = {
        class = "^(org.gnome.Nautilus)$",
        modal = false,
    },
    size = { "monitor_w * 0.64", "monitor_h * 0.72" },
})

hl.window_rule({
    name  = "float-imv",
    match = {
        class = "^(imv)$",
    },
    float = true,
    center = true,
})

hl.window_rule({
    name  = "float-mpv",
    match = {
        class = "^(mpv)$",
    },
    float = true,
    center = true,
})

hl.layer_rule({
    match = { namespace = "rofi" },
    blur = true,
})

local rofi_launcher = hl.layer_rule({
    name = "eva-rofi-launcher",
    match = { namespace = "^rofi$" },
    animation = "slide bottom",
    blur = false,
})
rofi_launcher:set_enabled(false)

hl.layer_rule({
    name = "eva-rofi-backdrop",
    match = { namespace = "^eva-rofi-backdrop$" },
    blur = true,
    animation = "fade",
})

hl.layer_rule({
    name = "eva-theme-selector-slide",
    match = { namespace = "^eva-theme-selector$" },
    animation = "slide bottom",
})

hl.layer_rule({
    name = "eva-theme-transition",
    match = { namespace = "^eva-theme-transition$" },
    no_anim = true,
})

hl.layer_rule({
    match = { namespace = "logout_dialog" },
    blur = true,
})

hl.layer_rule({
    match = { namespace = "swaync-control-center" },
    blur = true,
    ignore_alpha = 0.5,
    animation = "slide right",
})

hl.layer_rule({
    match = { namespace = "swaync-notification-window" },
    blur = true,
    ignore_alpha = 0.5,
})

return {
    set_rofi_launcher = function(enabled)
        rofi_launcher:set_enabled(enabled)
    end,
}
