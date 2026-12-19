# dots

Neon Dusk Hyprland dotfiles for a low-spec laptop
(Ryzen 5 3500U · Radeon Vega 8 · 6.7 GB RAM).

> **Entirely vibecoded.**

## What's inside

- **Hyprland** — direction-aware workspace slide, hand-tuned `expoOut` / `soft` /
  light `overshoot` curves, iGPU performance settings, and a keymap that mirrors
  [ilyamiro](https://github.com/ilyamiro)'s dots (with SUPER + Q kept as
  close-window). Helper scripts: workspace switch, year calendar toggle,
  16-wallpaper gallery, click-through bar panels, tabbed customization guide
  (SUPER + H), now-playing, clipboard, settings, focus timer, monitor focus,
  reload, screenshots, power menu, and an animated “what changed” welcome card.
- **Typography & motion** — **Chakra Petch** (six OFL weights bundled in
  `config/fonts/ChakraPetch/`) is the primary UI font across waybar, Cairo
  panels, the welcome card, wofi menus and the lock screen; JetBrainsMono Nerd
  Font stays as the icon fallback and terminal font. Panels and the welcome
  card run on cached surfaces with a 16 ms tick, per-character spring typing in
  the search box and a 60 fps-feel title/changelog reveal.
- **Lock screen** — `SUPER + L` locks with hyprlock over a blurred wallpaper
  with drifting snow (a separate transparent `snowlock.py` layer, since hyprlock
  cannot animate backgrounds). Snow can be switched to a static lock wallpaper
  from the customize menu.
- **Wallpapers** — sixteen 1920×1080 Wallhaven walls (neon streets, night
  skylines, space, artwork) selected for the Neon Dusk palette.
- **Waybar** — one flat 38 px Neon Dusk strip (no floating chips). Every
  module opens a live detail panel: CPU, memory, network, battery, audio, clock.
  The CPU and memory panels include a continuous stock-market-style 2-minute
  line chart (trend arrow, now/avg/peak/low, axis) fed by a tiny 3-second
  sampler daemon.
  Right-click for the full app (`btop`, `pavucontrol`, network editor, power menu).
  Workspace numbers are wrapped inside tiny ribbon-present boxes
  (`waybar/assets/gift-*.png`, regenerate with `scripts/render-gifts.py`):
  bright pink for the active workspace, dim plum for the rest, empty boxes for
  unused workspaces and red/green presents in Christmas mode.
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
  calendar and system monitor — all off by default), **Theme** (Neon Dusk
  palette swatches, click to copy) and **About** (version, changelog replay,
  GitHub). The search box animates each typed letter with a spring rise, scale
  and fade under a pink cursor; the panel reopens on the same tab after a
  toggle. State lives in `~/.config/hypr/state/`; with no state files the plain
  stock look is used.
- **Welcome screen** — the first login after an update plays the v2.1 animated
  “what changed” card: a cached nebula backdrop, a letter-staggered gradient
  title and changelog rows that slide in one at a time. It prewarms its
  surfaces so the reveal runs near 60 fps, closes itself after 18 seconds or on
  any key/click, and is replayable from Customize → About → What's new.
- **Cairo panels** — the bar details, customize guide, settings, power menu and
  widget picker are drawn by `neonpanel.py` (GTK + Cairo + Pango), with cached
  card and row surfaces. The CPU/RAM panels show one continuous 2-minute line
  with an area gradient and hover crosshair, not braille/block glyphs. Panels
  drop in from the top-right under the bar.
- **Wofi** — Chakra Petch styling for the app launcher, clipboard, now-playing,
  focus timer, year calendar and wallpaper gallery (with a Cairo panel fallback
  for info). The calendar is a dense 4×3 year sheet with a progress header.
- **Kitty** — Neon Dusk terminal.
- **Fastfetch** — torii-gate logo rendered through the kitty graphics protocol,
  section headers, live RAM/disk/Wi-Fi/battery bars.
- **Mako** — notification style.
- **Typing pop** — a short CC0 bubble pop on every key press, but only while a
  wofi menu or a Cairo panel is open (launcher, calendar, gallery, bar details,
  customize guide). Implemented as a small systemd user service; silent
  everywhere else.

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

Back up first, then copy:

```sh
cp -r config/hypr config/waybar config/wofi config/kitty \
      config/fastfetch config/mako ~/.config/
mkdir -p ~/.local/share/fonts
cp -r config/fonts/ChakraPetch ~/.local/share/fonts/
fc-cache -f
cp config/systemd/user/keysound.service config/systemd/user/sysstat.service \
      ~/.config/systemd/user/
sudo install -Dm644 config/udev/72-input-uaccess.rules \
      /etc/udev/rules.d/72-input-uaccess.rules
sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=input
systemctl --user daemon-reload
systemctl --user enable --now keysound.service    # typing pop in wofi menus
systemctl --user enable --now sysstat.service     # CPU/RAM history for bar charts
cp bashrc ~/.bashrc      # merge manually if you already have one
```

Log out and back in, or reload Hyprland. The wallpaper gallery is included and
works out of the box with `SUPER + W` (hyprpaper must be running). `SUPER + H`
opens the customize menu; if you do not want Christmas mode, extra bar widgets
or desktop widgets, leave it alone — everything optional is off by default and
the bar is exactly the flat strip described above. Chakra Petch is bundled, so
no font download is needed; if it is skipped, the UI falls back to
JetBrainsMono Nerd Font.
The lock screen's falling snow needs `python-cairo`; the typing pop needs
`python-evdev` and the udev rule above. The Cairo panels, desktop widgets and
welcome card need `python-gobject`, `python-cairo` and `gtk-layer-shell`.

## Notes

- Written for Hyprland 0.57.x (Lua config), Waybar 0.16, wofi 1.5, kitty 0.51.
- Palette is Neon Dusk: dark plum `#17111f`, hot pink `#ff5c9e`, orchid
  `#c77dff`, peach `#ffa657`, mint `#6ee7d8` — deliberately no blue accent.
- Hyprland 0.57 parses `hyprctl dispatch` as Lua; scripts send descriptors such
  as `hl.dsp.focus({ workspace = 3 })`.
- The network bar module reads iwd (`iwctl`); swap to `nmcli` if you use
  NetworkManager.
- Battery detail panel assumes `BAT1` with `charge_*` sysfs files; adjust
  `config/hypr/scripts/sysinfo.sh` for other hardware.
- Wallpapers are from [Wallhaven](https://wallhaven.cc); the original generated
  gradients are archived in `config/hypr/wallpapers/.generated-archive/`.

Built with AI, tested on real hardware. Enjoy.
