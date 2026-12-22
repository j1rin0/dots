# Hyprland — Neon Dusk rice

Config is **Lua** (`hyprland.lua`, Hyprland 0.57+). Reload with `hyprctl reload`,
validate with `Hyprland --verify-config`.

> The whole setup is **entirely vibecoded** — written with an AI, tested on the
> actual laptop.

## Install
On a fresh Arch machine, one command installs Hyprland plus the apps the rice
needs, copies the configs, bundled fonts, shell snippet and user services,
adds a **Hyprland** session entry to the login screen, enables `ly` on tty1
when no display manager is configured, and installs the keyboard `uaccess`
udev rule (one `sudo` prompt):

```sh
curl -fsSL https://raw.githubusercontent.com/j1rin0/dots/main/install.sh | bash
```

The installer backs up anything it replaces to
`~/.config/neon-dusk-backup-<timestamp>`, merges into `~/.config/` without
deleting `hypr/state`, wallpapers or your chosen wallpaper, keeps `~/.bashrc`
by sourcing a snippet, replays saved bar/Christmas state and re-derives the
wallpaper palette after updating.
Pass `--no-packages` to skip pacman, `--no-login` to skip the login setup,
`--no-udev` to skip the udev rule (typing pop stays silent) or `--no-bashrc`
to leave `~/.bashrc` untouched. From a clone, run `./install.sh`.

Update history for every push lives in `CHANGELOG.md` at the repository root.

## Update reminders
Every device with the dots runs `scripts/update-check.py` at Hyprland login
and every four hours through `systemd/user/update-check.timer`. It compares
the local `scripts/release.conf` with the same file on GitHub's `main` branch.
If the repo is newer it caches `state/update-available`, shows a desktop
notification with the release name and an **Update now** action (which runs
`scripts/update.sh` to open the installer in kitty), and repeats at most once
a day per version until the device catches up. `SUPER + H` → **About** also
shows an update row while a newer release is known. Package installation and
the udev rule are enabled by the installer, including `update-check.timer`.

## Portability
`hyprpaper.conf` and Waybar's persistent workspace list use the wildcard
output (`*`) instead of a fixed `eDP-1`, so the wallpaper and five workspace
gifts work in VMs (`Virtual-1`) and on external monitors too. The wallpaper
gallery rewrites the saved monitor to `*`, restarts `hyprpaper` if its IPC
does not respond, and the installer upgrades preserve your chosen wallpaper
path while fixing the monitor block.

## Session
After installing, log out (or reboot) and pick **Hyprland** in the `ly` display
manager (press `F2` to cycle sessions), then log in. If a display manager such
as SDDM, GDM, LightDM or greetd was already enabled, the installer leaves it
alone and the Hyprland option appears there instead.

## Keybinds

The layout mirrors ilyamiro's Hyprland dots (`imperative-dots`, serpantinum
shell). Every key does the same thing as his, with one deliberate exception:
**SUPER + Q closes the window** here instead of toggling music. His panel
shortcuts call his quickshell; the same panels are implemented locally with
waybar plus Cairo `neonpanel.py` cards — including the animated app launcher —
with wofi kept for the clipboard, now-playing, focus timer, year calendar and
wallpaper gallery.

## Typography
**Chakra Petch** is the primary UI typeface — waybar, the Cairo panels and
welcome card, wofi menus, the year calendar and hyprlock — set in SemiBold /
Bold weights so small labels stay crisp on the 1080p panel. JetBrainsMono
Nerd Font remains the icon fallback and the kitty terminal font. All six
OFL-licensed Chakra Petch styles ship with the dots
(`~/.config/fonts/ChakraPetch/` — six TTFs plus `OFL.txt`); install them with:

```sh
mkdir -p ~/.local/share/fonts
cp -r ~/.config/fonts/ChakraPetch ~/.local/share/fonts/
fc-cache -f
```

Panels detect the font through fontconfig and fall back to JetBrainsMono Nerd
Font automatically if it is missing.

## Keybinds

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
| SUPER + H | Customize menu (Christmas mode, bar + desktop widgets, look, toggles) |
| SUPER + Space | Play / pause |
| SUPER + L / XF86PowerOff | Lock screen with falling snow (hyprlock + snowlock) |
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
(`~/.cache/hypr-wallpapers/`); the **Random** and **Close** tiles follow the
active palette. The choice is applied live through hyprpaper, saved to
`hyprpaper.conf` for the next login, and immediately re-derives the whole UI
palette (see **Theme** below).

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
Every key press inside a wofi menu or a Cairo panel plays a short, soft pop. It
is deliberately scoped: the daemon (`scripts/keysoundd.py`) checks for a running
`wofi` process or a `neonpanel.py` command line on each key and stays silent
everywhere else — terminal, browser, games. The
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

## Lock screen
`SUPER + L` fades into hyprlock with snow drifting over the blurred wallpaper.
hyprlock 0.9.8 cannot animate or decode video backgrounds, so the snow is a
separate layer: `misc:session_lock_xray` keeps the compositor scene alive,
hyprlock renders a mostly transparent background, and `scripts/snowlock.py`
paints the blurred wallpaper plus ~160 palette-tinted flakes (text, pink
highlight and orchid roles) on a transparent fullscreen window underneath.
`hyprlock.conf` itself is recoloured with the rest of the UI, so the clock,
date, input ring and greeting follow the wallpaper. `scripts/lock.sh` starts
the snow layer, waits for it to map, then runs hyprlock and kills the snow when
the lock exits; it also refuses to stack a second locker. The wallpaper is
baked once into a static layer and only the snow layer is redrawn, so the lock
idles at 20 fps (~20% of one core) with no GPU effects. Change `FPS` in
`snowlock.py` for smoother or lighter snow. hyprlock shows the time, a
`date`-driven date line, and the user; `hypridle.conf` points its `lock_cmd` at
the same script (hypridle itself is currently not autostarted). Needs
`python-cairo`.

The **Lock-screen snow** switch in the customize menu (`state/snow`) keeps the
blurred wallpaper layer but runs `snowlock.py --static` (no flakes, no frame
timer), so the lock screen still matches the rest of the theme at zero idle
cost. With Christmas decorations on, an extra hyprlock label greets you with
`✧ merry christmas ✧`.

## Customize menu
`SUPER + H` opens a tabbed guide modelled on ilyamiro's panel: a left sidebar
switches between **Settings**, **System**, **Modules**, **Theme** and **About**.
`Tab` / `Shift + Tab` / `←` / `→` change tabs, `↑↓` move, `Enter` selects, and
typing filters the current tab. Each character you type slides in from the
side: it emerges from the right edge of its own cell in hot pink and settles
into the text colour, with an expanding pink underline pulse, a small entry
streak and yellow spark, while the caret stays solid during typing and only
blinks once you pause; rows are cached surfaces so the 16 ms tick
averages about 9 ms per redraw (~55–60 fps on the Vega 8). Selecting a toggle
applies it and reopens the guide on the same tab, so the new value is visible
immediately. Pressing `SUPER + H` again while open closes it, like the other
panels.

- **Settings** — Christmas decorations (`state/xmas`), bar height / position /
  opacity (`state/bar.conf`), animations (`state/animations`), the typing pop
  (`keysound.service`), lock-screen snow (`state/snow`), the wallpaper gallery
  and a reload action.
- **System** — live CPU/RAM/network/battery/disk summary, then user, distro,
  kernel, uptime and local time. The subsystem rows open the matching detail
  panel; the text rows copy their value.
- **Modules** — the optional bar widgets (`state/widgets`): CPU history graph,
  RAM history graph, network speed, disk usage, keyboard layout
  (`scripts/bar-lang.sh`), Bluetooth and system tray. Below them, a **Desktop
  Widgets** group (`state/desktop`) offers the Clock, Calendar and System
  monitor cards for the desktop itself. Every switch is inline and the core
  bar stays exactly as it is when the lists are empty. “Reset bar widgets” and
  “Reset desktop widgets” turn them all off.
- **Theme** — the live palette derived from the current wallpaper: a title
  with its source image, ten role swatches (base, surface, accent, secondary,
  warm, cool, success, warning, text, muted) that copy their hex value on
  click, and **Auto theme from wallpaper** to resample the active wallpaper.
- **About** — version (from `scripts/release.conf`), a replay of the animated
  changelog under the current update's own name, the GitHub link and a short
  description of the rice.

Everything it changes is stored as small text files under `~/.config/hypr/state/`
and defaults to the stock Neon Dusk look (and stock palette fallbacks) when
those files do not exist. Bar changes are applied by `scripts/bar-apply.py`,
which rewrites the waybar layout, regenerates `waybar/extra.css` from the
active palette and sends `SIGUSR2` to waybar. No restart needed.

## App launcher
`SUPER + D` runs `scripts/launcher.sh`, which opens the Cairo application
launcher (`neonpanel.py --launcher`). It scans installed `.desktop`
applications, draws their real icons, names and descriptions, filters live as
you type and launches the selected entry with `gio launch`. The search box
uses the same per-letter side-slide typing animation as the customize panel.
Use arrows / mouse / scroll to move, Enter to launch, Esc or `SUPER + D` again
to close. Switching workspaces kills the launcher along with the other panels.

Press `Ctrl+P` or right-click a row to pin/unpin an app: pinned entries get a
`PINNED` badge and stay at the top. Unpinned entries are sorted by launch count
and recency, stored with the pinned list in `state/launcher.json`, so frequent
and recent picks rise while unused apps stay alphabetical. Search tokens match
names, descriptions, keywords and word initials (`tfm` → Thunar File Manager,
`vsc` → Visual Studio Code, `nf` → Neon Files).

## Welcome screen
The first login after an update opens an animated “what changed” card
(`scripts/welcome.py`, wrapped by `welcome.sh`). The version 2.2 card prewarms
its backdrop, gradient title, card chrome and row surfaces before it maps, so
the reveal holds ~60 fps on the Vega 8: the title's letters drop in one at a
time, the changelog rows slide in with a soft stagger, nebula particles drift
behind the card, and it closes itself after 18 seconds — or on any key, click
or `Esc`. **Every update gives the card a new title and colour theme**: change
`RELEASE_VERSION` / `RELEASE_NAME` / `RELEASE_TAB` in `scripts/release.conf`
and `UPDATE_THEME` in `scripts/welcome.py`. The big gradient title renders
`RELEASE_NAME` (auto-shrinking if needed) while Neon Dusk remains the small
version badge. v2.2's title is **Blue Christmas** with midnight blue surfaces,
frost-blue/icy accents and star-gold highlights; it is replayable from
**Customize → About → Blue Christmas · v2.2**. The version it has already
shown lives in `state/welcome`, so it appears once per update;
`welcome.sh --force` ignores that check.

### Christmas mode
With Christmas decorations on, the whole rice dresses up without touching the
core layout:

- Waybar: santa hats over the clock and battery, a candy-stripe bottom border,
  and red/green garland dots either side of the clock (`scripts/xmas-bar.sh`).
  Generated CSS lives in `waybar/xmas.css` (from `santa-hat.png` /
  `candy-stripe.png` in `waybar/assets/`).
- Hyprland: active window borders switch to red / white / green on reload.
- Wofi: rose/lime menu borders and a rose→lime selected row (the palette's
  warning/success accents); injected into each wofi stylesheet by
  `scripts/render-xmas.sh` (wofi resolves `@import` against the working
  directory, so the rules are appended between `xmas:begin/end` markers
  instead).
- Hyprlock: the greeting label above the time.

Turning it off restores every rule and the normal Neon Dusk border gradient.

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
- The Cairo UIs run on 16 ms ticks with cached chrome, cached row surfaces and
  a prewarmed welcome card; `neonpanel.py` redraws average under 10 ms while
  opening, switching tabs or animating typed characters, and the welcome card
  runs near 60 fps during its intro. Desktop widgets only redraw when a
  second, date or two-second system sample changes.

## Bar
The bar is a single flat strip tinted from the active wall palette (waybar's
stylesheet, opacity file, module icon colours, detail panels and optional
widgets all read the same palette). Clicking a module opens a live detail
panel (`scripts/sysinfo.sh`) that drops in from the top-right corner, just
under the bar, with the same motion used by every other shortcut panel:

- **CPU** — usage, temperature, load, top processes, and a continuous
  stock-style 2-minute line chart (trend ▲/▼, now, average, peak and low)
- **Memory** — RAM and swap, available memory, the heaviest processes, and the
  same market-style 2-minute chart for RAM
- **Network** — interface, SSID, signal, IP, gateway, MAC, total traffic
- **Battery** — charge, time left, power draw, energy, health, cycles
- **Audio** — output device, volume, mute, microphone, active streams
- **Clock** — time, date, week, timezone, uptime, kernel

Right-click a module for its full app (`btop`, `pavucontrol`, network editor,
power menu); middle-click the volume module to mute. Clicking any module while
a panel is open closes it, and `Esc` always dismisses it.

The history chart in the CPU/RAM panels is fed by `scripts/sysstatd.py`
(`sysstat.service`), a tiny sampler that writes CPU% and RAM% every 3 seconds
to a 40-sample ring buffer in `$XDG_RUNTIME_DIR/hypr-sysstat` (~2 minutes).
`scripts/neonpanel.py` draws it as one continuous Catmull-Rom line with an area
gradient, grid, stats and a hover crosshair — no braille or block glyphs. The
optional bar widgets use the compact `scripts/sparkline.py` instead. The clock
panel follows the system timezone (this machine is on `Europe/Athens`).

Workspace digits sit inside small ribbon-wrapped presents
(`waybar/assets/gift-*.png`, regenerated by `scripts/render-gifts.py`):
occupied workspaces show a closed plum box, the active one pops its lid off
with a warm glow, sun-ray burst and sparkles, and closing frames play when you
switch away; unused workspaces are empty boxes, and Christmas mode uses
red/green wrapping with the same open/close animation (the fixed festive gift
assets stay red/green; layout accents follow the wallpaper palette). Each
present carries a dark number plate where waybar's digit sits, so workspace
numbers stay readable at a glance.

Optional bar widgets are off by default and live in the **Modules** tab of the
customize guide (`SUPER + H`).

## Desktop widgets
The same **Modules** tab has a **Desktop Widgets** section with three opt-in
cards: **Clock** (big gradient time with seconds, weekday and date),
**Calendar** (current month, today highlighted, week number) and **System**
(CPU, memory and disk gradient bars plus uptime). All three are off by
default; choices live in `state/desktop`. `scripts/desktop-widgets.sh reload`
starts, restarts or stops `scripts/desktopwidgets.py`, which paints one
right-aligned stack of 300 px cards (26 px from the right edge, 68 px from the
top, under the bar) on a single click-through **BOTTOM** layer-shell surface
named `neondesktop`. The cards therefore live on the desktop itself — never
in the bar — and pointer events pass straight through to the wallpaper and
windows underneath. Chrome, shadows, labels and the month grid are cached and
redrawn only when the second, system sample or date changes (clock 1 s, system
sample 2 s), so idle cost is one wake-up per second.

## Fastfetch
New terminal windows opened inside Hyprland print the custom Neon Dusk
fastfetch banner automatically (interactive bash, once per terminal). It uses
a crisp kitty-protocol **festive Arch Linux logo** (gradient Arch “A” wearing
a Santa hat with holly, strung with colourful lights and surrounded by
ornaments and snowflakes; no ASCII art), section headers, live
RAM/disk/Wi-Fi/battery bars and a palette strip. Its text colours and gradient
artwork follow the wallpaper palette: `scripts/theme.py` recolours
`config.jsonc` and `art/arch-xmas.svg`, then re-renders `arch-xmas.png`.
Config: `~/.config/fastfetch/config.jsonc`, artwork:
`~/.config/fastfetch/art/arch-xmas.png` (vector source: `arch-xmas.svg`).

## Files
- `hyprland.lua` — main compositor config
- `hyprpaper.conf` — wallpaper (hyprpaper 0.8+ `wallpaper {}` block)
- `hyprlock.conf` — lock screen
- `hypridle.conf` — idle / suspend
- `scripts/lock.sh` — lock wrapper that starts the snow layer and hyprlock
- `scripts/snowlock.py` — falling-snow layer drawn behind hyprlock
- `wallpapers/` — 16-wallpaper gallery used by `SUPER + W`
- `scripts/workspace.sh` — workspace switch that dismisses open panels
- `scripts/wallpaper-picker.sh` — `SUPER + W` gallery (re-themes on pick)
- `scripts/theme.py` — samples the active wallpaper, writes the palette and
  recolours the UI files in place
- `scripts/neonpalette.py` — shared palette loader for Python tools, with
  stock Neon Dusk fallbacks
- `scripts/calendar-toggle.sh` — `SUPER + S` toggle wrapper
- `scripts/calendar-year.py` — year calendar renderer
- `scripts/keysoundd.py` — typing pop, active only while a menu/panel is open
- `sounds/type-pop.wav` — CC0 pop clip used by the daemon
- `scripts/launcher.sh` — `SUPER + D` Cairo app launcher (real icons + animated search)
- `scripts/release.conf` — current release version, theme name and What's new label
- `scripts/wofi-toggle.sh` — generic wofi toggle helper (calendar, timers, etc.)
- `scripts/sysinfo.sh` — click-through bar detail panels
- `scripts/neonpanel.py` — Cairo/Pango card renderer for the app launcher, menus and detail panels
- `scripts/desktopwidgets.py`, `scripts/desktop-widgets.sh` — click-through
  desktop clock / calendar / system cards (opt-in, off by default)
- `scripts/render-gifts.py` — regenerates the wrapped-present workspace assets
  including the lid-open and closing animation frames
- `scripts/sysstatd.py` — 3 s CPU/RAM sampler for the panel charts (`sysstat.service`)
- `scripts/sparkline.py` — compact block history for the optional bar widgets
- `scripts/bar-apply.py` — applies customize state to waybar
- `scripts/bar-set.sh` — cycles bar height/position/opacity
- `scripts/customize.sh` — tabbed `SUPER + H` guide
- `scripts/customize-widgets.sh` — standalone widget picker (also reachable from the guide)
- `scripts/welcome.py`, `scripts/welcome.sh` — animated, update-themed “what changed” card
- `scripts/xmas.sh`, `scripts/render-xmas.sh`, `scripts/xmas-bar.sh`,
  `scripts/xmas-lock-label.sh` — Christmas mode toggle, CSS generator, garland
  modules and lock greeting
- `scripts/bar-stats.sh`, `scripts/bar-net.sh`, `scripts/bar-disk.sh`,
  `scripts/bar-lang.sh` — optional bar widget scripts
- `scripts/toggle-anim.sh`, `scripts/toggle-snow.sh`,
  `scripts/toggle-keysound.sh` — customize menu switches
- `scripts/media.sh` — `SUPER + P` now-playing panel
- `scripts/clipboard.sh` — `SUPER + C` clipboard picker
- `scripts/settings.sh` — `SUPER + Shift + S` settings menu
- `scripts/focustime.sh` — `SUPER + Shift + T` focus timer
- `scripts/nextmonitor.sh` — `SUPER + Tab` monitor focus
- `scripts/reload.sh` — `SUPER + R` reload
- `scripts/screenshot.sh` — screenshot helper
- `scripts/powermenu.sh` — power menu (also drawn by `neonpanel.py`)
- `scripts/generate-wallpapers.sh` — regenerate the archived gradient set
- `../fonts/ChakraPetch/` — bundled Chakra Petch font family (OFL)
- `../fastfetch/` — fastfetch config and festive Arch artwork
- `../waybar/`, `../wofi/`, `../kitty/`, `../mako/` — bar / wofi popups / terminal / notifications

## Theme
The palette is wallpaper-reactive. `scripts/theme.py` samples the active
hyprpaper wallpaper with ImageMagick (96×54 RGB thumbnail), weights saturated
pixels by saturation and lightness, groups hues into pink, warm, lime, mint
and orchid families and maps them onto the Neon Dusk role set:

- **base / base_top / base_soft / shadow / deep** — plum backgrounds whose
  hue follows the wallpaper's dominant warmth or violet (clamped 268–314°).
- **pink / hot / pink_hi / rose** — primary accent; taken directly from pink
  or warm wallpapers, or pulled from an orchid/blue-dominant wall into magenta.
- **orchid** — secondary accent; raw blue/violet hues are folded toward
  violet (282–316°), never left cyan-blue.
- **peach / yellow / mint / lime** — warm and cool highlights; mint is clamped
  to 160–184°, lime to 88–150° so nothing drifts into blue.
- **text / white / lavender / soft / muted_hi / muted_mid / muted / muted_lo /
  dim / dim2 / line** — lilac-tinted neutrals derived from the base hue.

The generator validates every result and refuses any saturated role in the
190–270° blue band. Roles are written to `~/.config/hypr/state/palette.json`
(runtime Python access through `scripts/neonpalette.py`) and
`~/.config/hypr/state/palette.env` (shell scripts and widgets). Then these
files are recoloured in place from the previous palette (or the stock literals
on the first run):

- `waybar/style.css`, `waybar/extra.css`, `waybar/xmas.css`,
  `waybar/config.jsonc` (module icon colours)
- `wofi/style.css`, `calendar.css`, `info.css`, `wallpaper.css`
- `hypr/hyprlock.conf`, `hypr/hyprland.lua` (border gradients, inactive border,
  shadow)
- `kitty/kitty.conf`, `mako/config`, `fastfetch/config.jsonc`,
  `fastfetch/art/arch-xmas.svg` (+ re-rendered `arch-xmas.png`)

Clients are reloaded only when their files changed: waybar gets `SIGUSR2`,
Hyprland `hyprctl reload`, kitty `SIGUSR1`, mako `makoctl reload`, and live
desktop widgets restart. `theme.py` runs at Hyprland autostart, after every
wallpaper pick in `SUPER + W`, and from Customize → Theme → Auto theme from
wallpaper. It is cheap on the 3500U (one thumbnail decode) and idempotent.

Stock fallbacks (used before the first sample or if state/palette.json is
missing) are the original Neon Dusk values: plum `#17111f`, surface `#22192e`,
hot pink `#ff5c9e`, orchid `#c77dff`, peach `#ffa657`, mint `#6ee7d8`, lime
`#7ee787`, rose `#ff6b81`, lilac text `#f7edff`, muted `#8e7aa6`.

```sh
~/.config/hypr/scripts/theme.py                   # re-derive from active wallpaper
~/.config/hypr/scripts/theme.py path/to/wall.jpg  # sample a specific image
~/.config/hypr/scripts/theme.py --print           # dump palette JSON, no writes
~/.config/hypr/scripts/theme.py --dry-run         # print summary, no writes
~/.config/hypr/scripts/theme.py --no-reload       # write files, skip reloads
```

No blue accent on the desktop: borders, bar, launcher, calendar, lock screen,
notifications, terminal and fastfetch all share the wallpaper-derived
pink/orchid/orange/mint family. (The What's new card is themed per update
instead — v2.2 intentionally uses Blue Christmas colours.)

## Credit
Keybind layout and overall restraint inspired by
[ilyamiro](https://github.com/ilyamiro)'s dotfiles. Wallpapers from
[Wallhaven](https://wallhaven.cc). Everything else is vibecoded for this laptop.
