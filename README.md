# dots

Neon Dusk Hyprland dotfiles for a low-spec laptop
(Ryzen 5 3500U · Radeon Vega 8 · 6.7 GB RAM).

The whole rice — bar, panels, lock screen, notifications, terminal and fetch —
recolours itself from the active wallpaper around the Neon Dusk palette,
always staying blue-free on the desktop. The What's new card is the one
deliberate exception: each update dresses it in its own release theme and name.

> **Entirely vibecoded.**

Every update is listed newest-first in
[`CHANGELOG.md`](CHANGELOG.md).

## What's inside

- **Hyprland** — direction-aware workspace slide, hand-tuned `expoOut` / `soft` /
  light `overshoot` curves, iGPU performance settings, and a keymap that mirrors
  [ilyamiro](https://github.com/ilyamiro)'s dots (with SUPER + Q kept as
  close-window). Helper scripts: workspace switch, year calendar toggle,
  16-wallpaper gallery, click-through bar panels, tabbed customization guide
  (SUPER + H), now-playing, clipboard, settings, focus timer, monitor focus,
  reload, screenshots, power menu, an animated Cairo app launcher (SUPER + D),
  and an animated “what changed” welcome card.
- **Typography & motion** — **Chakra Petch** (six OFL weights bundled in
  `config/fonts/ChakraPetch/`) is the primary UI font across waybar, Cairo
  panels, the welcome card, wofi menus and the lock screen; JetBrainsMono Nerd
  Font stays as the icon fallback and terminal font. Panels, the app launcher
  and the welcome card run on cached surfaces with a 16 ms tick; the search box
  slides each typed letter in from the side — a hot-pink character emerging
  from the right edge of its cell and settling into the text colour, with an
  expanding pink underline pulse, yellow spark and a caret that holds steady
  while you type — plus a 60 fps-feel title/changelog reveal.
- **Lock screen** — `SUPER + L` locks with hyprlock over a blurred wallpaper
  with palette-tinted snow (a separate transparent `snowlock.py` layer, since
  hyprlock cannot animate backgrounds). Lock colours follow the active theme;
  snow can be switched to a static lock wallpaper from the customize menu.
- **Wallpapers** — sixteen 1920×1080 Wallhaven walls (neon streets, night
  skylines, space, artwork). Picking one updates hyprpaper **and** re-derives
  the whole UI palette from the image (see Notes).
- **Waybar** — one flat 38 px strip tinted from the wallpaper palette (no
  floating chips). Every module opens a live detail panel: CPU, memory,
  network, battery, audio, clock.
  The CPU and memory panels include a continuous stock-market-style 2-minute
  line chart (trend arrow, now/avg/peak/low, axis) fed by a tiny 3-second
  sampler daemon.
  Right-click for the full app (`btop`, `pavucontrol`, network editor, power menu).
  Workspace numbers are wrapped inside tiny ribbon-present boxes
  (`waybar/assets/gift-*.png`, regenerate with `scripts/render-gifts.py`):
  the active one pops its lid open with a warm glow and sparkles, and closes
  again when you leave; idle ones stay closed plum boxes, unused ones are
  empty, and Christmas mode swaps in red/green presents with the same open and
  close animation.
- **Desktop widgets (opt-in)** — a **Clock** card (gradient time with seconds
  and date), **Calendar** card and **System** card (CPU/memory/disk bars) drawn
  by `desktopwidgets.py` on one click-through BOTTOM layer-shell surface on the
  desktop itself (top-right, under the bar) — completely separate from waybar.
  All off by default; toggled from Customize → Modules (`state/desktop`).
- **Customize menu (SUPER + H)** — an ilyamiro-style tabbed guide:
  **Settings** (Christmas decorations, bar height/position/opacity, animations,
  typing pop, lock snow, wallpaper, reload), **System** (live CPU/RAM/network/
  battery/disk plus user, distro, kernel, uptime and clock), **Modules** (pick
  optional bar widgets — CPU/RAM history graphs, network speed, disk, keyboard
  layout, Bluetooth, tray — plus the opt-in **desktop widgets** — clock,
  calendar and system monitor — all off by default), **Theme** (the live
  wallpaper-derived palette with its source wallpaper and ten role swatches,
  click to copy, plus **Auto theme from wallpaper** to resample) and **About**
  (version, changelog replay, GitHub). The search box slides each typed letter
  in from the side in hot pink — emerging from the right edge of its cell and
  settling into the text colour — with an expanding underline pulse and yellow
  spark, while the caret stays solid until you pause before blinking; the panel
  reopens on the same tab after a toggle. State lives in
  `~/.config/hypr/state/`; with no state files the stock Neon Dusk look is used.
- **Animated app launcher** — `SUPER + D` opens a Cairo card with real
  application icons, names and descriptions, multi-word live filtering across
  names/descriptions/keywords, arrow-key navigation, mouse hover/click and
  scrolling. The search box uses the same per-letter side-slide typing
  animation as the panels. Pin favourites with `Ctrl+P` or right-click (a
  `PINNED` badge keeps them on top); unpinned apps sort by launch count and
  recency saved in `state/launcher.json`, and search also matches initials
  (`tfm` → Thunar File Manager, `nf` → Neon Files). The same key closes it,
  `Esc` dismisses it and workspace switches close it; Enter launches the
  selected application.
- **Welcome screen** — the first login after an update plays the v2.2 animated
  “what changed” card: a cached nebula backdrop, a letter-staggered gradient
  title and changelog rows that slide in one at a time. It prewarms its
  surfaces so the reveal runs near 60 fps, closes itself after 18 seconds or on
  any key/click, and is replayable from Customize → About → its update-themed
  entry. Every update gives the card a new big-title name and colour theme
  (`release.conf` + `UPDATE_THEME` in `welcome.py`); v2.2's title is
  **Blue Christmas** (midnight blue, frost blue, icicles and star gold) while
  Neon Dusk stays as the small version badge. Its version is remembered in
  `state/welcome`, so it shows once per update.
- **Cairo panels** — the app launcher, bar details, customize guide, settings,
  power menu and widget picker are drawn by `neonpanel.py` (GTK + Cairo +
  Pango), with cached card and row surfaces (the launcher paints only visible
  rows from cached layouts and app icons). The CPU/RAM panels show one
  continuous 2-minute line with an area gradient and hover crosshair, not
  braille/block glyphs. Panels drop in from the top-right under the bar.
- **Wofi** — Chakra Petch styling for the clipboard, now-playing, focus timer,
  year calendar and wallpaper gallery (with a Cairo panel fallback for info).
  The calendar is a dense 4×3 year sheet with a progress header.
- **Kitty** — terminal palette recoloured from the wallpaper (open windows
  reload on `SIGUSR1`).
- **Fastfetch** — festive Arch Linux logo (gradient Arch “A” in a Santa hat
  with holly, string lights, ornaments and snowflakes) rendered through the
  kitty graphics protocol, section headers, live RAM/disk/Wi-Fi/battery bars;
  text colours and the logo artwork are re-rendered from the wallpaper
  palette.
- **Mako** — notification style with wallpaper-tinted background and border.
- **Typing pop** — a short CC0 bubble pop on every key press, but only while a
  wofi menu or a Cairo panel is open (app launcher, calendar, gallery, bar
  details, customize guide). Implemented as a small systemd user service;
  silent everywhere else.

## Keybinds at a glance

`SUPER` is the Windows key.

| Keys | Action |
|------|--------|
| SUPER + Return / F / E | Terminal / Firefox / Files |
| SUPER + Q, Alt + F4 | Close window |
| SUPER + arrows | Focus · +Ctrl move · +Shift resize |
| SUPER + 1..0 | Switch workspace · +Shift send window |
| SUPER + D / R / L | Launcher / reload / lock |
| SUPER + W / S / C | Wallpapers / calendar / clipboard |
| SUPER + P / B / N / V | Now playing / battery / network / audio |
| SUPER + H | Tabbed guide (settings, system, modules, theme, about) |
| SUPER + Shift + S / T | Settings / focus timer |
| SUPER + Tab | Focus next monitor |
| SUPER + Escape | Power menu |

## Install

One command — the installer downloads the latest `main` tarball, backs up
anything it replaces to `~/.config/neon-dusk-backup-<timestamp>`, installs the
configs and bundled fonts, enables the two user services, and adds the
keyboard udev rule (asks for `sudo` once):

```sh
curl -fsSL https://raw.githubusercontent.com/j1rin0/dots/main/install.sh | bash
```

It merges into `~/.config/` without deleting your existing `hypr/state`,
`hypr/wallpapers` or chosen wallpaper, replays saved bar/Christmas state and
re-derives the wallpaper palette after updating. Prefer to inspect or clone it
first?

```sh
git clone --depth=1 https://github.com/j1rin0/dots.git /tmp/dots
less /tmp/dots/install.sh
/tmp/dots/install.sh
```

Skip the root-owned udev rule with `--no-udev` (then the typing pop stays
silent), or leave `~/.bashrc` untouched with `--no-bashrc`:

```sh
curl -fsSL https://raw.githubusercontent.com/j1rin0/dots/main/install.sh |
    bash -s -- --no-udev
```

Log out and back in, or reload Hyprland (`SUPER + R`), then `SUPER + H` opens the
customize menu. Everything optional — Christmas mode, extra bar modules and
desktop widgets — is off by default, so the bar is the flat strip described
above. Chakra Petch is bundled; if skipped, the UI falls back to JetBrainsMono
Nerd Font. Runtime extras: `python-cairo` (snow lock), `python-evdev` + the
udev rule (typing pop), and `python-gobject`, `python-cairo`,
`gtk-layer-shell` (Cairo panels, desktop widgets and welcome card).

## Notes

- Written for Hyprland 0.57.x (Lua config), Waybar 0.16, wofi 1.5, kitty 0.51.
- The palette is derived from the active wallpaper by
  `config/hypr/scripts/theme.py`: it samples the image with ImageMagick, picks
  hue families from its saturated pixels and maps them onto Neon Dusk roles —
  plum base, pink accent, orchid secondary, warm peach/yellow, mint/lime cool
  accents and lilac text. Blue and cyan-blue hues are folded into mint or
  orchid, so the UI stays deliberately **blue-free**. Stock fallbacks (used
  before the first sample): dark plum `#17111f`, hot pink `#ff5c9e`, orchid
  `#c77dff`, peach `#ffa657`, mint `#6ee7d8`. The What's new card is separate
  from this palette and wears its release theme instead (v2.2 = Blue Christmas,
  as requested for that update).
- Theme state lives in `~/.config/hypr/state/palette.json` and `palette.env`.
  Switching wallpapers in the gallery (`SUPER + W`) re-derives it
  automatically; theme.py recolours in place waybar's CSS, module formats and
  opacity file, the wofi stylesheets, `hyprlock.conf`, `hyprland.lua`
  borders/shadow, `kitty.conf`, the mako config and fastfetch config + festive
  Arch logo, then reloads waybar, Hyprland, kitty, mako and desktop widgets. Run it
  by hand with `~/.config/hypr/scripts/theme.py` (`--print` dumps the palette
  as JSON, `--dry-run` previews, `--no-reload` only writes files, and an
  optional wallpaper path applies that image without changing hyprpaper).
- Hyprland 0.57 parses `hyprctl dispatch` as Lua; scripts send descriptors such
  as `hl.dsp.focus({ workspace = 3 })`.
- The network bar module reads iwd (`iwctl`); swap to `nmcli` if you use
  NetworkManager.
- Battery detail panel assumes `BAT1` with `charge_*` sysfs files; adjust
  `config/hypr/scripts/sysinfo.sh` for other hardware.
- Wallpapers are from [Wallhaven](https://wallhaven.cc); the original generated
  gradients are archived in `config/hypr/wallpapers/.generated-archive/`.

Built with AI, tested on real hardware. Enjoy.
