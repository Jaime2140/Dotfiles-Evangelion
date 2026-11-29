---@module 'hl'

require("autostart")
require("keybinds")
require("windowrules")

hl.monitor({
    output   = "HDMI-A-1",
    mode     = "1366x768@60",
    position = "0x0",
    scale    = 1,
})

hl.monitor({
    output   = "eDP-1",
    mode     = "1920x1080@144",
    position = "0x768",
    scale    = 1,
})

hl.monitor({
    output   = "DP-1",
    mode     = "720x480@59.94",
    position = "1920x768",
    scale    = 1,
})

hl.workspace_rule({
    workspace = "1",
    monitor = "eDP-1",
    default = true,
})

hl.workspace_rule({
    workspace = "2",
    monitor = "HDMI-A-1",
    default = true,
})

hl.workspace_rule({
    workspace = "3",
    monitor = "HDMI-A-1",
})

hl.workspace_rule({
    workspace = "4",
    monitor = "HDMI-A-1",
})

hl.workspace_rule({
    workspace = "5",
    monitor = "DP-1",
    default = true,
    gaps_out = { top = 20, right = 30, bottom = 15, left = 30 },
})

hl.env("XCURSOR_THEME", "catppuccin-mocha-mauve-cursors")

hl.env("XCURSOR_SIZE", "24")

hl.env("HYPRCURSOR_SIZE", "24")

hl.env("XDG_CURRENT_DESKTOP", "Hyprland")

hl.env("XDG_SESSION_TYPE", "wayland")

hl.env("XDG_SESSION_DESKTOP", "Hyprland")

hl.env("LIBVA_DRIVER_NAME", "nvidia")

hl.env("XDG_SESSION_TYPE", "wayland")

hl.env("GBM_BACKEND", "nvidia-drm")

hl.env("__GLX_VENDOR_LIBRARY_NAME", "nvidia")

hl.env("AQ_DRM_DEVICES", "/dev/dri/card1:/dev/dri/card0")

hl.env("QT_QPA_PLATFORMTHEME", "qt5ct")

hl.env("QT_WAYLAND_DISABLE_WINDOWDECORATION", "1")

hl.env("QT_AUTO_SCREEN_SCALE_FACTOR", "1")

hl.config({
    input = {
        kb_layout = "latam",
        follow_mouse = 1,
        sensitivity = 0,
        touchpad = {
            natural_scroll = false,
        },
    },
})

local function theme_borders()
    local file = io.open(os.getenv("HOME") .. "/.config/hypr/colors.conf", "r")
    if not file then return nil end

    local palette = file:read("*a")
    file:close()
    local active = palette:match("col%.active_border%s*=%s*([^\r\n]+)")
    local inactive = palette:match("col%.inactive_border%s*=%s*(rgba?%(%x+%))")
    local colors = {}
    if active then
        for color in active:gmatch("rgba?%(%x+%)") do
            table.insert(colors, color)
        end
    end
    if #colors == 0 or not inactive then return nil end

    return {
        active_border = { colors = colors, angle = tonumber(active:match("(%d+)deg")) or 0 },
        inactive_border = inactive,
    }
end

hl.config({
    general = {
        gaps_in = 5,
        gaps_out = 5,
        border_size = 3,
        resize_on_border = true,
        allow_tearing = false,
        layout = "dwindle",
        col = theme_borders() or {
            active_border   = { colors = {"rgb(3e2473)", "rgb(8a5ef0)", "rgb(76ff03)", "rgb(387a00)"}, angle = 90 },
            inactive_border = "rgba(2d2345aa)",
        }
    },
})

hl.config({
    decoration = {
        rounding = 0,
        rounding_power = 2,
        active_opacity = 1.0,
        inactive_opacity = 0.95,
        shadow = {
            enabled = true,
            range = 4,
            render_power = 3,
            color = 0xee1a1a1a,
        },
        blur = {
            enabled = true,
            size = 3,
            passes = 2,
            vibrancy = 0.1696,
            ignore_opacity = true,
        },
    },
})

hl.config({
    animations = {
        enabled = true,
    },
})

hl.curve("softBounce", { type = "bezier", points = { {0.34, 1.15}, {0.64, 1} } })
hl.curve("easeOutQuint", { type = "bezier", points = { {0.23, 1}, {0.32, 1} } })
hl.curve("easeInQuint", { type = "bezier", points = { {0.68, 0}, {0.77, 0} } })
hl.curve("linear", { type = "bezier", points = { {0, 0}, {1, 1} } })
hl.curve("almostLinear", { type = "bezier", points = { {0.5, 0.5}, {0.75, 1} } })

hl.animation({ leaf = "global", enabled = true, speed = 10, bezier = "default" })
hl.animation({ leaf = "layersIn", enabled = true, speed = 3.5, bezier = "easeOutQuint" })
hl.animation({ leaf = "layersOut", enabled = true, speed = 3.5, bezier = "easeInQuint" })
hl.animation({ leaf = "fadeLayers", enabled = true, speed = 3.5, bezier = "linear" })
hl.animation({ leaf = "border", enabled = true, speed = 5.39, bezier = "easeOutQuint" })
hl.animation({ leaf = "windows", enabled = true, speed = 4.0, bezier = "softBounce", style = "slide" })
hl.animation({ leaf = "windowsIn", enabled = true, speed = 4.0, bezier = "softBounce", style = "slide top" })
hl.animation({ leaf = "windowsOut", enabled = true, speed = 3.5, bezier = "easeOutQuint", style = "slide bottom" })
hl.animation({ leaf = "windowsMove", enabled = true, speed = 4.0, bezier = "softBounce" })
hl.animation({ leaf = "fadeIn", enabled = true, speed = 1.73, bezier = "almostLinear" })
hl.animation({ leaf = "fadeOut", enabled = true, speed = 1.46, bezier = "almostLinear" })
hl.animation({ leaf = "fade", enabled = true, speed = 3.03, bezier = "linear" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 4.0, bezier = "softBounce", style = "slide" })

hl.config({
    master = {
        new_status = "master",
    },
})

hl.config({
    misc = {
        force_default_wallpaper = 0,
        disable_hyprland_logo = true,
    },
})

hl.config({
    xwayland = {
        force_zero_scaling = true,
    },
})

hl.config({
    dwindle = {
        preserve_split = true,
    },
})
