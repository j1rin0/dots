# dots

Neon Dusk — Hyprland dotfiles for a low-spec laptop (Ryzen 5 3500U · Radeon
Vega 8 · 6.7 GB RAM), built for Arch Linux.

## Install

One command installs Hyprland and the apps the rice uses, copies the configs
and fonts, adds the **Hyprland** option to your login screen and enables a
display manager (`ly` on tty1 if you do not already have one). It asks for
`sudo` once for packages, login setup and the keyboard udev rule:

```sh
curl -fsSL https://raw.githubusercontent.com/j1rin0/dots/main/install.sh | bash
```

Log out or reboot, pick **Hyprland** at the login screen, and log in.

From a clone, run `./install.sh`. Optional flags:

| Flag | What it skips |
|------|---------------|
| `--no-packages` | pacman package installation |
| `--no-login` | Hyprland login-session / display-manager setup |
| `--no-udev` | keyboard udev rule for the typing pop |
| `--no-bashrc` | leaves `~/.bashrc` untouched |

The installer backs up replaced files to
`~/.config/neon-dusk-backup-<timestamp>`, merges into `~/.config/` without
deleting your state or wallpapers, and keeps your chosen wallpaper across
updates. After an update, log out and back in (or press `SUPER + R`).

Installed devices check GitHub at login and every four hours. When a newer
release is published, a notification with an **Update now** action appears,
and `SUPER + H` → **About** shows an update row until the device is updated.

## Keybinds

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
| SUPER + H | Guide (settings, system, modules, theme, about) |
| SUPER + Shift + S / T | Settings / focus timer |
| SUPER + Tab | Focus next monitor |
| SUPER + Escape | Power menu |
| Print / Shift + Print / SUPER + Print | Screenshot area / area / full screen |

## More

- Update history: [`CHANGELOG.md`](CHANGELOG.md)
- Detailed config and script notes: [`config/hypr/README.md`](config/hypr/README.md)
