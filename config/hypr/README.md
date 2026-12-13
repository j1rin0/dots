# Hyprland — Neon Dusk rice

Config is **Lua** (`hyprland.lua`, Hyprland 0.57+). Reload with `hyprctl reload`,
validate with `Hyprland --verify-config`.

> The whole setup is **entirely vibecoded** — written with an AI, tested on the
> actual laptop.

## Session
Log out of KDE, then pick **Hyprland** in the `ly` display manager (press `F2`
to cycle sessions), and log in.

## Keybinds

The layout mirrors ilyamiro's Hyprland dots (`imperative-dots`, serpantinum
shell). Every key does the same thing as his, with one deliberate exception:
**SUPER + Q closes the window** here instead of toggling music. His panel
shortcuts call his quickshell; the same panels are implemented locally with
waybar + wofi.

| Keys | Action |
|------|--------|
| SUPER + Return | Terminal (kitty) |
| SUPER + F | Firefox |
| SUPER + E | File manager (thunar) |
| **SUPER + Q** / Alt + F4 | Close window *(exception to the mirror)* |
| SUPER + Alt + F | Fullscreen (maximized) |
| SUPER + Shift + F | Toggle floating |
| SUPER + arrows | Focus window |
| SUPER + Ctrl + arrows | Move window |
| SUPER + Shift + arrows | Resize window |
| SUPER + 1..0 | Switch workspace (panels close first) |
| SUPER + Shift + 1..0 | Move window to workspace |
| SUPER + Tab | Focus next monitor |
| 3-finger horizontal swipe | Switch workspace |
| SUPER + drag (LMB/RMB) | Move / resize window |
| SUPER + D | App launcher (same key closes it) |
| SUPER + R | Reload Hyprland config + bar |
| SUPER + C | Clipboard history (cliphist + wofi) |
| SUPER + P | Now playing panel (playerctl) |
| SUPER + Shift + S | Settings menu |
| SUPER + B | Battery details |
| SUPER + W | Wallpaper gallery |
| SUPER + S | Toggle year calendar (same key closes it) |
| SUPER + N | Network details |
| SUPER + Shift + T | Focus timer |
| SUPER + V | Audio details |
| SUPER + H | Keybind cheat sheet |
| SUPER + Space | Play / pause |
| SUPER + L / XF86PowerOff | Lock screen (hyprlock) |
| SUPER + Escape | Power menu *(kept from rice)* |
| SUPER + Shift + Q | Log out of Hyprland *(kept from rice)* |
| Print / Shift + Print | Screenshot region |
| SUPER + Print / SUPER + Shift + Print | Screenshot full screen |
| Volume / brightness / media keys | Work natively |

No image annotator is installed, so the `Shift + Print` variants take the same
screenshot as their base keys (no edit step). `swayosd-client` is also absent;
brightness and volume go straight through `brightnessctl` / `wpctl`.

## Animations
Movement uses an `expoOut` curve, fades a soft ease, and new windows a light
`overshoot`. Workspaces use a direction-aware **slide** (speed 4) so they travel
the way you move, with `slidefadevert` only for the special workspace. Nothing
bounces; the point is fast, sharp motion on the Vega 8.

## Wallpapers
`SUPER + W` opens a wofi image gallery with sixteen 1920×1080 wallpapers in
`wallpapers/`. The set is a curated mix of Wallhaven photography and artwork
(neon streets, night skylines, space, illustration), chosen to sit around the
Neon Dusk palette. Each tile uses a cached 16:9 thumbnail
(`~/.cache/hypr-wallpapers/`), plus **Random** and **Close** tiles. The choice is
applied live through hyprpaper and saved to `hyprpaper.conf` for the next login.

The original eight generated gradients are archived in
`wallpapers/.generated-archive/` and can be regenerated with
`scripts/generate-wallpapers.sh` if you want them back.

## Calendar
`SUPER + S` toggles a full-year Pango calendar rendered by
`scripts/calendar-year.py` in a wofi popup. The twelve months sit in a dense
4×3 sheet under a year-progress header, so the panel is filled instead of
half-empty; today is a filled chip. Pressing `SUPER + S` again (or `Esc`)
closes it — the toggle wrapper keeps a PID file in `$XDG_RUNTIME_DIR`. Style:
`~/.config/wofi/calendar.conf` / `calendar.css`.

## Typing sound
Every key press inside a wofi menu plays a short, soft pop. It is deliberately
scoped: the daemon (`scripts/keysoundd.py`) checks for a running `wofi` process
on each key and stays silent everywhere else — terminal, browser, games. The
0.2 s clip is a CC0 recording ("Bubble Pop UI" by el_boss, Freesound 669918,
via StoryCut's public-domain pop pack), stored at `sounds/type-pop.wav`.
Modifiers, locks, auto-repeat, arrows and F-keys are skipped so fast typing
stays light.

Input devices are readable through a udev uaccess rule
(`/etc/udev/rules.d/72-input-uaccess.rules`: `SUBSYSTEM=="input",
KERNEL=="event*", TAG+="uaccess"`), which grants only the active seat user
access. The listener runs as a systemd user unit:
`systemctl --user enable --now keysound.service` (unit in
`~/.config/systemd/user/keysound.service`).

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
The bar is a single flat Neon Dusk strip. Clicking a module opens a live
detail panel (`scripts/sysinfo.sh`) that drops in from the top-right corner,
just under the bar, with the same motion used by every other shortcut panel:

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
New terminal windows opened inside Hyprland print the custom Neon Dusk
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
- `wallpapers/` — 16-wallpaper gallery used by `SUPER + W`
- `scripts/workspace.sh` — workspace switch that dismisses open panels
- `scripts/wallpaper-picker.sh` — `SUPER + W` gallery
- `scripts/calendar-toggle.sh` — `SUPER + S` toggle wrapper
- `scripts/calendar-year.py` — year calendar renderer
- `scripts/keysoundd.py` — typing pop, active only while wofi is open
- `sounds/type-pop.wav` — CC0 pop clip used by the daemon
- `scripts/wofi-toggle.sh` — generic wofi toggle used by `SUPER + D`
- `scripts/sysinfo.sh` — click-through bar detail panels
- `scripts/guide.sh` — `SUPER + H` cheat sheet
- `scripts/media.sh` — `SUPER + P` now-playing panel
- `scripts/clipboard.sh` — `SUPER + C` clipboard picker
- `scripts/settings.sh` — `SUPER + Shift + S` settings menu
- `scripts/focustime.sh` — `SUPER + Shift + T` focus timer
- `scripts/nextmonitor.sh` — `SUPER + Tab` monitor focus
- `scripts/reload.sh` — `SUPER + R` reload
- `scripts/screenshot.sh` — screenshot helper
- `scripts/powermenu.sh` — power menu
- `scripts/generate-wallpapers.sh` — regenerate the archived gradient set
- `../fastfetch/` — fastfetch config and torii artwork
- `../waybar/`, `../wofi/`, `../kitty/`, `../mako/` — bar / launcher / terminal / notifications

## Theme
Neon Dusk: dark plum base `#17111f`, hot pink `#ff5c9e`, orchid `#c77dff`,
peach `#ffa657`, mint `#6ee7d8`, lime `#7ee787`, rose `#ff6b81`,
lilac text `#f7edff`. No blue accent: borders, bar, launcher, calendar,
notifications, terminal and fastfetch all share the pink/purple/orange family.

## Credit
Keybind layout and overall restraint inspired by
[ilyamiro](https://github.com/ilyamiro)'s dotfiles. Wallpapers from
[Wallhaven](https://wallhaven.cc). Everything else is vibecoded for this laptop.
