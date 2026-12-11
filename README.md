# dots

Tokyo Night Hyprland dotfiles for a low-spec laptop
(Ryzen 5 3500U · Radeon Vega 8 · 6.7 GB RAM).

> **Entirely vibecoded.**

## What's inside

- **Hyprland** — hand-tuned animations (`expoOut`, `soft`, light `overshoot`),
  performance settings for the iGPU, keybinds, and helper scripts:
  year calendar toggle, wallpaper gallery, click-through bar info panels,
  generic wofi toggle, screenshot helper, power menu.
- **Waybar** — one flat 38 px Tokyo Night strip (no floating chips). Every
  module opens a live detail panel: CPU, memory, network, battery, audio, clock.
  Right-click for the full app (`btop`, `pavucontrol`, network editor, power menu).
- **Wofi** — app launcher, year calendar, wallpaper gallery, info popups.
- **Kitty** — Tokyo Night terminal.
- **Fastfetch** — torii-gate logo rendered through the kitty graphics protocol,
  section headers, live RAM/disk/Wi-Fi/battery bars.
- **Mako** — notification style.
- **btop** — theme.

## Install

Back up first, then copy:

```sh
cp -r config/hypr config/waybar config/wofi config/kitty \
      config/fastfetch config/mako config/btop ~/.config/
cp bashrc ~/.bashrc      # merge manually if you already have one
```

Log out and back in, or reload Hyprland. Wallpapers are not included; generate
your own set with `config/hypr/scripts/generate-wallpapers.sh`.

## Notes

- Written for Hyprland 0.57.x (Lua config), Waybar 0.16, wofi 1.5, kitty 0.51.
- The network bar module reads iwd (`iwctl`); swap to `nmcli` if you use
  NetworkManager.
- Battery detail panel assumes `BAT1` with `charge_*` sysfs files; adjust
  `config/hypr/scripts/sysinfo.sh` for other hardware.

Built with AI, tested on real hardware. Enjoy.
