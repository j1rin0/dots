-- ============================================================
--  Hyprland — Neon Dusk rice (Lua config, Hyprland 0.57+)
--  Reload: hyprctl reload      Validate: Hyprland --verify-config
-- ============================================================

------------------
---- PROGRAMS ----
------------------
local terminal    = "kitty"
local fileManager = "thunar"
local menu        = "$HOME/.config/hypr/scripts/launcher.sh"

------------------
----  STATE  ----
------------------
-- Opt-in switches written by the SUPER + H customize menu. Missing files use
-- the defaults, so a fresh clone behaves like the plain Neon Dusk setup.
local home = os.getenv("HOME")
local function state_on(name, default)
    local handle = io.open(home .. "/.config/hypr/state/" .. name, "r")
    if not handle then return default end
    local value = handle:read("*l")
    handle:close()
    if value == nil then return default end
    return value == "on"
end

local xmas          = state_on("xmas", false)
local animations_on = state_on("animations", true)
local border_colors = {
    "rgba(ff5c9eff)", "rgba(ffa657ff)", "rgba(c77dffff)",
}
if xmas then
    border_colors = { "rgba(ff6b81ff)", "rgba(f7edffff)", "rgba(7ee787ff)" }
end

------------------
---- MONITORS ----
------------------
hl.monitor({
    output   = "",
    mode     = "preferred",
    position = "auto",
    scale    = 1.0,
})

-------------------------
---- ENVIRONMENT -------
-------------------------
hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")
hl.env("QT_QPA_PLATFORM", "wayland")
hl.env("QT_WAYLAND_DISABLE_WINDOWDECORATION", "1")
hl.env("GDK_BACKEND", "wayland,x11")
hl.env("XDG_CURRENT_DESKTOP", "Hyprland")
hl.env("XDG_SESSION_TYPE", "wayland")
hl.env("XDG_SESSION_DESKTOP", "Hyprland")
hl.env("ELECTRON_OZONE_PLATFORM_HINT", "auto")
hl.env("MOZ_ENABLE_WAYLAND", "1")

------------------
---- AUTOSTART ----
------------------
hl.on("hyprland.start", function()
    hl.exec_cmd("dbus-update-activation-environment --systemd WAYLAND_DISPLAY XDG_CURRENT_DESKTOP HYPRLAND_INSTANCE_SIGNATURE")
    hl.exec_cmd("waybar")
    hl.exec_cmd("hyprpaper")
    hl.exec_cmd("mako")
    hl.exec_cmd("/usr/lib/hyprpolkitagent/hyprpolkitagent")
    -- hl.exec_cmd("hypridle")
    -- nm-applet is redundant with waybar's network module (saves ~40 MB).
    -- hl.exec_cmd("nm-applet --indicator")
    hl.exec_cmd("wl-paste --type text --watch cliphist store")
    hl.exec_cmd("wl-paste --type image --watch cliphist store")
    -- History sampler for the CPU/RAM panels; the unit is also enabled in
    -- systemd, this just makes sure the graph is warm on the first click.
    hl.exec_cmd("systemctl --user start sysstat.service")
    -- Animated "what changed" card, once per version.
    hl.exec_cmd("sh -c 'sleep 2.5; $HOME/.config/hypr/scripts/welcome.sh --auto'")
    -- Remind this device when GitHub has a newer release than release.conf.
    hl.exec_cmd("sh -c 'sleep 4; $HOME/.config/hypr/scripts/update-check.py'")
    -- Desktop widgets (opt-in from SUPER + H -> Modules): clock, calendar, system.
    hl.exec_cmd("$HOME/.config/hypr/scripts/desktop-widgets.sh reload")
    -- Keep the wallpaper-derived palette in sync even if the wallpaper was
    -- changed outside the SUPER + W gallery (only reloads clients on change).
    hl.exec_cmd("$HOME/.config/hypr/scripts/theme.py --quiet")
end)

------------------------
---- LOOK AND FEEL ----
------------------------
hl.config({
    general = {
        gaps_in     = 5,
        gaps_out    = 10,
        border_size = 2,
        col = {
            active_border   = { colors = border_colors, angle = 45 },
            inactive_border = "rgba(3a2a4daa)",
        },
        resize_on_border = true,
        allow_tearing    = false,
        layout           = "dwindle",
    },

    decoration = {
        rounding         = 12,
        active_opacity   = 1.0,
        inactive_opacity = 0.96,
        shadow = {
            enabled      = true,
            range        = 14,
            render_power = 2,
            color        = 0xcc0e0a14,
        },
        blur = {
            enabled           = true,
            size              = 4,
            passes            = 2,
            vibrancy          = 0.15,
            new_optimizations = true,
        },
    },

    -- Keep the hardware cursor alive at the panel rate.  The default 24 Hz
    -- minimum is what makes the pointer feel like it is running at 10 fps
    -- while the GPU is busy.
    cursor = {
        min_refresh_rate    = 60,
        no_hardware_cursors = 0,
    },

    -- async_commit reduces hardware-cursor latency; the new scheduler adds
    -- triple buffering only when the GPU cannot keep up.
    render = {
        async_commit          = true,
        new_render_scheduling = true,
    },

    animations = { enabled = animations_on },

    misc = {
        force_default_wallpaper = 0,
        disable_hyprland_logo   = true,
        -- Keep the live scene under the lock surface so the snow layer shows
        -- through hyprlock's transparent background.
        session_lock_xray       = true,
        session_lock_blur       = false,
    },
})

-- Curves: expo-out for movement, a soft ease for fades, and a tiny
-- overshoot on window open so new windows land with a bit of character.
hl.curve("expoOut",  { type = "bezier", points = { { 0.16, 1 }, { 0.3, 1 } } })
hl.curve("soft",     { type = "bezier", points = { { 0.25, 0.1 }, { 0.25, 1 } } })
hl.curve("overshoot",{ type = "bezier", points = { { 0.34, 1.02 }, { 0.64, 1 } } })

hl.animation({ leaf = "global",           enabled = true, speed = 7, bezier = "soft" })
hl.animation({ leaf = "windows",          enabled = true, speed = 4, bezier = "overshoot" })
hl.animation({ leaf = "windowsIn",        enabled = true, speed = 4, bezier = "expoOut", style = "popin 88%" })
hl.animation({ leaf = "windowsOut",       enabled = true, speed = 3, bezier = "soft",    style = "popin 84%" })
hl.animation({ leaf = "windowsMove",      enabled = true, speed = 5, bezier = "expoOut" })
hl.animation({ leaf = "border",           enabled = true, speed = 6, bezier = "soft" })
hl.animation({ leaf = "fade",             enabled = true, speed = 5, bezier = "soft" })
hl.animation({ leaf = "fadeIn",           enabled = true, speed = 5, bezier = "soft" })
hl.animation({ leaf = "fadeOut",          enabled = true, speed = 4, bezier = "soft" })
hl.animation({ leaf = "fadeLayers",       enabled = true, speed = 4, bezier = "soft" })
hl.animation({ leaf = "layers",           enabled = true, speed = 3, bezier = "soft" })
hl.animation({ leaf = "layersIn",         enabled = true, speed = 3.2, bezier = "expoOut" })
hl.animation({ leaf = "layersOut",        enabled = true, speed = 2.4, bezier = "soft" })
hl.animation({ leaf = "fadeLayersIn",     enabled = true, speed = 2.4, bezier = "soft" })
hl.animation({ leaf = "fadeLayersOut",    enabled = true, speed = 2, bezier = "soft" })
-- Direction-aware slide: workspaces travel the way you move, with a tiny
-- fade so the cross-over never looks like a card shuffle.
hl.animation({ leaf = "workspaces",       enabled = true, speed = 4, bezier = "expoOut", style = "slide" })
hl.animation({ leaf = "specialWorkspace", enabled = true, speed = 4, bezier = "expoOut", style = "slidefadevert 15%" })
hl.animation({ leaf = "zoomFactor",       enabled = true, speed = 4, bezier = "expoOut" })

hl.config({
    dwindle = {
        preserve_split = true,
    },
    master = {
        new_status = "master",
    },
})

----------------
---- INPUT ----
----------------
hl.config({
    input = {
        kb_layout  = "us",
        follow_mouse = 1,
        sensitivity  = 0,
        numlock_by_default = true,
        touchpad = {
            natural_scroll      = true,
            tap_to_click        = true,
            disable_while_typing = true,
            clickfinger_behavior = true,
        },
    },
})

hl.gesture({
    fingers   = 3,
    direction = "horizontal",
    action    = "workspace",
})

---------------------------
---- KEYBINDINGS ----
---------------------------
-- Mirrors ilyamiro's Hyprland keybindings one-for-one, except SUPER + Q
-- (kept as close-window here). His panel keys call his quickshell shell;
-- the same actions are wired to the local waybar / wofi panels instead.
local mainMod = "SUPER"
local scripts = "$HOME/.config/hypr/scripts"

-- Mouse & gestures (same as his)
hl.bind(mainMod .. " + mouse:272", hl.dsp.window.drag(),   { mouse = true })
hl.bind(mainMod .. " + mouse:273", hl.dsp.window.resize(), { mouse = true })

-- Window management
hl.bind("ALT + F4",                hl.dsp.window.close())
hl.bind(mainMod .. " + Q",         hl.dsp.window.close())   -- exception to the mirror
hl.bind(mainMod .. " + ALT + F",   hl.dsp.window.fullscreen({ mode = "maximized", action = "toggle" }))
hl.bind(mainMod .. " + SHIFT + F", hl.dsp.window.float({ action = "toggle" }))

hl.bind(mainMod .. " + SHIFT + Left",  hl.dsp.window.resize({ x = -50, y = 0, relative = true }), { repeating = true })
hl.bind(mainMod .. " + SHIFT + Right", hl.dsp.window.resize({ x = 50,  y = 0, relative = true }), { repeating = true })
hl.bind(mainMod .. " + SHIFT + Up",    hl.dsp.window.resize({ x = 0, y = -50, relative = true }), { repeating = true })
hl.bind(mainMod .. " + SHIFT + Down",  hl.dsp.window.resize({ x = 0, y = 50,  relative = true }), { repeating = true })

hl.bind(mainMod .. " + CTRL + Left",  hl.dsp.window.move({ direction = "l" }))
hl.bind(mainMod .. " + CTRL + Right", hl.dsp.window.move({ direction = "r" }))
hl.bind(mainMod .. " + CTRL + Up",    hl.dsp.window.move({ direction = "u" }))
hl.bind(mainMod .. " + CTRL + Down",  hl.dsp.window.move({ direction = "d" }))

hl.bind(mainMod .. " + Left",  hl.dsp.focus({ direction = "left" }))
hl.bind(mainMod .. " + Right", hl.dsp.focus({ direction = "right" }))
hl.bind(mainMod .. " + Up",    hl.dsp.focus({ direction = "up" }))
hl.bind(mainMod .. " + Down",  hl.dsp.focus({ direction = "down" }))

-- Applications
hl.bind(mainMod .. " + Return", hl.dsp.exec_cmd(terminal))
hl.bind(mainMod .. " + F",      hl.dsp.exec_cmd("firefox"))
hl.bind(mainMod .. " + E",      hl.dsp.exec_cmd(fileManager))

-- Shell panels (his qs_manager.sh toggle <panel>)
hl.bind(mainMod .. " + D",      hl.dsp.exec_cmd(menu))
hl.bind(mainMod .. " + R",      hl.dsp.exec_cmd("bash " .. scripts .. "/reload.sh"))
hl.bind(mainMod .. " + C",      hl.dsp.exec_cmd(scripts .. "/clipboard.sh"))
hl.bind(mainMod .. " + P",      hl.dsp.exec_cmd(scripts .. "/media.sh"))
hl.bind(mainMod .. " + SHIFT + S", hl.dsp.exec_cmd(scripts .. "/settings.sh"))
hl.bind(mainMod .. " + B",      hl.dsp.exec_cmd(scripts .. "/sysinfo.sh battery"))
hl.bind(mainMod .. " + W",      hl.dsp.exec_cmd(scripts .. "/wallpaper-picker.sh"))
hl.bind(mainMod .. " + S",      hl.dsp.exec_cmd(scripts .. "/calendar-toggle.sh"))
hl.bind(mainMod .. " + N",      hl.dsp.exec_cmd(scripts .. "/sysinfo.sh network"))
hl.bind(mainMod .. " + SHIFT + T", hl.dsp.exec_cmd(scripts .. "/focustime.sh"))
hl.bind(mainMod .. " + V",      hl.dsp.exec_cmd(scripts .. "/sysinfo.sh audio"))
hl.bind(mainMod .. " + H",      hl.dsp.exec_cmd(scripts .. "/customize.sh"))

-- Media
hl.bind(mainMod .. " + SPACE", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPause",      hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPlay",       hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioPrev",       hl.dsp.exec_cmd("playerctl previous"),   { locked = true })
hl.bind("XF86AudioNext",       hl.dsp.exec_cmd("playerctl next"),       { locked = true })
hl.bind("XF86AudioMicMute",    hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle"),      { locked = true, repeating = true })
hl.bind("XF86AudioMute",       hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"),        { locked = true, repeating = true })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"),        { locked = true, repeating = true })
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("wpctl set-volume -l 1.5 @DEFAULT_AUDIO_SINK@ 5%+"), { locked = true, repeating = true })

-- Brightness (swayosd isn't installed; brightnessctl is the local stand-in)
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd("brightnessctl -q set 5%-"), { locked = true, repeating = true })
hl.bind("XF86MonBrightnessUp",   hl.dsp.exec_cmd("brightnessctl -q set +5%"), { locked = true, repeating = true })

-- Screenshots (no annotation tool installed: edit variants map to area/full)
hl.bind("Print",                 hl.dsp.exec_cmd(scripts .. "/screenshot.sh area"))
hl.bind("SHIFT + Print",         hl.dsp.exec_cmd(scripts .. "/screenshot.sh area"))
hl.bind("SUPER + Print",         hl.dsp.exec_cmd(scripts .. "/screenshot.sh full"))
hl.bind("SUPER + SHIFT + Print", hl.dsp.exec_cmd(scripts .. "/screenshot.sh full"))

-- Lock (lock.sh draws the snow layer behind hyprlock)
hl.bind("XF86PowerOff",   hl.dsp.exec_cmd(scripts .. "/lock.sh"), { locked = true })
hl.bind(mainMod .. " + L", hl.dsp.exec_cmd(scripts .. "/lock.sh"), { repeating = true, locked = true })

-- Workspaces 1-10 (script dismisses open panels first, then switches)
for i = 1, 10 do
    local key = i % 10
    hl.bind(mainMod .. " + " .. key,         hl.dsp.exec_cmd(scripts .. "/workspace.sh " .. i))
    hl.bind(mainMod .. " + SHIFT + " .. key, hl.dsp.exec_cmd(scripts .. "/workspace.sh " .. i .. " move"))
end

-- Monitor focus
hl.bind(mainMod .. " + TAB", hl.dsp.exec_cmd(scripts .. "/nextmonitor.sh"))

-- Kept from the Tokyo Night rice (no counterpart in his config)
hl.bind(mainMod .. " + Escape",    hl.dsp.exec_cmd(scripts .. "/powermenu.sh"))
hl.bind(mainMod .. " + SHIFT + Q", hl.dsp.exit())

------------------------------
---- WINDOWS AND LAYERS ----
------------------------------
hl.window_rule({
    name  = "float-pavucontrol",
    match = { class = "^(pavucontrol)$" },
    float = true,
    size  = "800 600",
    center = true,
})

hl.window_rule({
    name  = "float-nm-editor",
    match = { class = "^(nm-connection-editor)$" },
    float = true,
    size  = "900 650",
    center = true,
})

hl.window_rule({
    name  = "float-blueman",
    match = { class = "^(blueman-manager)$" },
    float = true,
    center = true,
})

hl.window_rule({
    name  = "suppress-maximize",
    match = { class = ".*" },
    suppress_event = "maximize",
})

hl.window_rule({
    name  = "kitty-opacity",
    match = { class = "^(kitty)$" },
    opacity = "0.92 0.85",
})

hl.window_rule({
    name  = "thunar-opacity",
    match = { class = "^(thunar)$" },
    opacity = "0.96 0.90",
})

-- The snow layer behind hyprlock: borderless fullscreen, no compositor effects.
hl.window_rule({
    name  = "snowlock",
    match = { class = "snowlock" },
    float = true,
    border_size = 0,
    rounding = 0,
    no_shadow = true,
    no_blur = true,
    no_anim = true,
    opacity = "1 1",
})

-- Blur the bars / launchers / notifications. Wofi and mako also get the
-- right-edge slide that makes the shortcut panels feel attached to the bar.
hl.layer_rule({
    name  = "blur-waybar",
    match = { namespace = "^(waybar)$" },
    blur  = true,
    no_anim = true,
})

hl.layer_rule({
    name  = "slide-wofi-right",
    match = { namespace = "^(wofi)$" },
    blur  = true,
    ignore_alpha = 0.15,
    animation = "slide right",
})

hl.layer_rule({
    name  = "slide-notifications-right",
    match = { namespace = "^(notifications)$" },
    blur  = true,
    ignore_alpha = 0.15,
    animation = "slide right",
})
