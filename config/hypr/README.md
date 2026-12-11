# Hyprland — Tokyo Night rice

Config is **Lua** (`hyprland.lua`, Hyprland 0.57+). Reload with `hyprctl reload`,
validate with `Hyprland --verify-config`.

## Session
Log out of KDE, then pick **Hyprland** in the `ly` display manager (press `F2`
to cycle sessions), and log in.

## Keybinds (ilymiro layout, SUPER = Windows key)

Ported from ilyamiro's Hyprland dots (`serpantinum`). His panel keys call his
own quickshell (`serpantinum msg ...`), so they are wired to the local
waybar/wofi/KDE tools instead.

| Keys | Action |
|------|--------|
| SUPER + Return | Terminal (kitty) |
| SUPER + F | Firefox |
| SUPER + E | File manager (thunar) |
| SUPER + Q / Alt + F4 | Close window |
| SUPER + Alt + F | Fullscreen (maximized) |
| SUPER + Shift + F | Toggle floating |
| SUPER + arrows | Focus window |
| SUPER + Ctrl + arrows | Move window |
| SUPER + Shift + arrows | Resize window |
| SUPER + 1..0 | Switch workspace |
| SUPER + Shift + 1..0 | Move window to workspace |
| 3-finger horizontal swipe | Switch workspace |
| SUPER + drag (LMB/RMB) | Move / resize window |
| SUPER + R | Reload Hyprland config |
| SUPER + D | App launcher (wofi, same key closes it) |
| SUPER + C | Clipboard history (cliphist + wofi) |
| SUPER + M / SUPER + Space | Play / pause (playerctl) |
| SUPER + B | System monitor (btop) |
| SUPER + W | Wallpaper gallery (thumbnails, random, close) |
| SUPER + S | Toggle year calendar (same key closes it) |
| SUPER + N | Network settings |
| SUPER + V | Volume (pavucontrol) |
| SUPER + H | System settings (KDE) |
| SUPER + A | Toggle waybar |
| SUPER + L / XF86PowerOff | Lock screen (hyprlock) |
| SUPER + Escape | Power menu *(kept from rice)* |
| SUPER + Shift + Q | Log out of Hyprland *(kept from rice)* |
| Print / Shift + Print | Screenshot region |
| SUPER + Print / SUPER + Shift + Print | Screenshot full screen |
| Volume / brightness / media keys | Work natively |

No image annotator is installed, so the `Shift + Print` variants take the same
screenshot as their base keys (no edit step).

## Wallpapers
`SUPER + W` opens a wofi image gallery for the eight Tokyo Night wallpapers in
`wallpapers/`. Each tile shows a cached 16:9 thumbnail (`~/.cache/hypr-wallpapers/`),
plus **Random** and **Close** tiles. The choice is applied live through hyprpaper
and saved to `hyprpaper.conf` for the next login. Regenerate the set with
`scripts/generate-wallpapers.sh`.

## Calendar
`SUPER + S` toggles a full-year Pango calendar rendered by
`scripts/calendar-year.py` in a wofi popup; today is highlighted. Pressing
`SUPER + S` again (or `Esc`) closes it — the toggle wrapper keeps a PID file in
`$XDG_RUNTIME_DIR`. Style: `~/.config/wofi/calendar.conf` / `calendar.css`.

## Performance
Tuned for the 6.7 GB / Ryzen 5 3500U laptop:

- `render:async_commit = true` and `render:new_render_scheduling = true`
  (lower hardware-cursor latency; triple buffering only when the GPU falls behind).
- `cursor:min_refresh_rate = 60` so the pointer does not crawl while the GPU is busy.
- Blur at 2 passes / size 4, shadow range 14 / render power 2, inactive opacity 0.96.
- Curves hand-tuned for the iGPU: `expoOut` for movement, `soft` for fades,
  and a light `overshoot` on window open. Slightly longer decays, no bouncy
  springs, so motion reads smooth instead of abrupt.
- `nm-applet` is not started (waybar's network module replaces it, ~40 MB saved).
- Swap is zram (`/dev/zram0`, 3.3 GB) so the machine does not thrash on disk.

## Bar
The bar is a single flat Tokyo Night strip. Clicking a module opens a live
detail panel (`scripts/sysinfo.sh`):

- **CPU** — usage, per-core load, frequency, packages, GPU load/temp, top processes
- **Memory** — RAM/cache/swap/disk bars and the heaviest processes
- **Network** — interface, SSID, signal, IP, gateway, MAC, total traffic
- **Battery** — charge, time left, power draw, energy, health, cycles
- **Audio** — output device, volume, mute, microphone, active streams
- **Clock** — time, date, week, timezone, uptime, kernel

Right-click a module for its full app (`btop`, `pavucontrol`, network editor,
power menu); middle-click the volume module to mute. Clicking any module while
a panel is open closes it, and `Esc` always dismisses it.

## Fastfetch
New terminal windows opened inside Hyprland print the custom Tokyo Night
fastfetch banner automatically (interactive bash, once per terminal). It uses
a crisp kitty-protocol **torii gate under a moon ring** (no ASCII art), section
headers, live RAM/disk/Wi-Fi/battery bars and a palette strip. Config:
`~/.config/fastfetch/config.jsonc`, artwork:
`~/.config/fastfetch/art/torii.png` (vector source: `torii.svg`).

## Files
- `hyprland.lua` — main compositor config
- `hyprpaper.conf` — wallpaper (hyprpaper 0.8+ `wallpaper {}` block)
- `hyprlock.conf` — lock screen
- `hypridle.conf` — idle / suspend
- `wallpaper.png` — legacy generated wallpaper
- `wallpapers/` — 8 wallpapers used by `SUPER + W`
- `scripts/wallpaper-picker.sh` — `SUPER + W` gallery
- `scripts/calendar-toggle.sh` — `SUPER + S` toggle wrapper
- `scripts/wofi-toggle.sh` — generic wofi toggle used by `SUPER + D`
- `scripts/sysinfo.sh` — click-through bar detail panels
- `scripts/calendar-year.py` — year calendar renderer
- `scripts/generate-wallpapers.sh` — regenerate the wallpaper set
- `../fastfetch/` — fastfetch config and droplet artwork
- `../waybar/`, `../wofi/`, `../kitty/`, `../mako/` — bar / launcher / terminal / notifications

## Theme
Tokyo Night: deep navy `#1a1b26`, blue `#7aa2f7`, purple `#bb9af7`, cyan `#7dcfff`,
green `#9ece6a`, yellow `#e0af68`, red `#f7768e`.
