# dots

Neon Dusk Hyprland dotfiles for a low-spec laptop
(Ryzen 5 3500U · Radeon Vega 8 · 6.7 GB RAM).

> **Entirely vibecoded.**

## What's inside

- **Hyprland** — direction-aware workspace slide, hand-tuned `expoOut` / `soft` /
  light `overshoot` curves, iGPU performance settings, and a keymap that mirrors
  [ilyamiro](https://github.com/ilyamiro)'s dots (with SUPER + Q kept as
  close-window). Helper scripts: workspace switch, year calendar toggle,
  16-wallpaper gallery, click-through bar panels, cheat sheet, now-playing,
  clipboard, settings, focus timer, monitor focus, reload, screenshots, power menu.
- **Wallpapers** — sixteen 1920×1080 Wallhaven walls (neon streets, night
  skylines, space, artwork) selected for the Neon Dusk palette.
- **Waybar** — one flat 38 px Neon Dusk strip (no floating chips). Every
  module opens a live detail panel: CPU, memory, network, battery, audio, clock.
  Right-click for the full app (`btop`, `pavucontrol`, network editor, power menu).
- **Wofi** — app launcher, year calendar, wallpaper gallery, info panels. Every
  panel drops in from the top-right corner under the bar, so each shortcut feels
  connected to the bar instead of popping up in the middle of the screen. The
  calendar is a dense 4×3 year sheet with a progress header.
- **Kitty** — Neon Dusk terminal.
- **Fastfetch** — torii-gate logo rendered through the kitty graphics protocol,
  section headers, live RAM/disk/Wi-Fi/battery bars.
- **Mako** — notification style.
- **Typing pop** — a short CC0 bubble pop on every key press, but only while a
  wofi menu is open (launcher, calendar, gallery, info panels). Implemented as a
  small systemd user service; silent everywhere else.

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
| SUPER + H | Keybind cheat sheet |
| SUPER + Shift + S / T | Settings / focus timer |
| SUPER + Tab | Focus next monitor |
| SUPER + Escape | Power menu |

## Install

Back up first, then copy:

```sh
cp -r config/hypr config/waybar config/wofi config/kitty \
      config/fastfetch config/mako ~/.config/
cp config/systemd/user/keysound.service ~/.config/systemd/user/
sudo install -Dm644 config/udev/72-input-uaccess.rules \
      /etc/udev/rules.d/72-input-uaccess.rules
sudo udevadm control --reload && sudo udevadm trigger --subsystem-match=input
systemctl --user daemon-reload
systemctl --user enable --now keysound.service    # typing pop in wofi menus
cp bashrc ~/.bashrc      # merge manually if you already have one
```

Log out and back in, or reload Hyprland. The wallpaper gallery is included and
works out of the box with `SUPER + W` (hyprpaper must be running).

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
