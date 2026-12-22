# Changelog

What changed in each version of `j1rin0/dots`, sorted newest → oldest.
Each heading is the update version; commit links point at the GitHub history.

## v2.2 — Animated launcher & Blue Christmas What's new

- **Animated app launcher.** `SUPER + D` now opens a Cairo/Pango card drawn by
  `neonpanel.py --launcher` (`scripts/launcher.sh`) instead of wofi: real app
  icons from the icon theme, name and description rows, multi-word live
  filtering across names/descriptions/keywords, keyboard navigation, mouse
  hover/click and scroll. The same key closes it, `Esc` dismisses it, and
  workspace switches close it too.
- **The side-slide typing animation now runs in the launcher search** as well:
  each new character enters from the right edge of its cell in hot pink,
  slides into place and fades to the text colour with an underline pulse,
  streak, spark and hold-while-typing caret.
- **Version 2.2** across the About tab, panel footer and welcome card, driven
  by a single `scripts/release.conf` (`RELEASE_VERSION`, `RELEASE_NAME`,
  `RELEASE_TAB`).
- **Update-themed What's new card.** Every update now gets a fresh name and a
  colour theme of its own; v2.2 is **Blue Christmas** with midnight blue
  surfaces, frost blue/icy accents and star gold highlights. The big gradient
  title itself shows the update name (`BLUE CHRISTMAS` for v2.2) while Neon
  Dusk stays as the small version badge, and the Customize → About entry is
  renamed to match. The card's content was refreshed for the launcher release.
  The desktop palette stays wallpaper-derived and blue-free.
- **Changelog headings use version numbers** (`v2.2`, `v2.1.5`, …) instead of
  dates, still sorted newest → oldest.
- **Launcher favourites, frecency & fuzzy initials.** Press `Ctrl+P` or
  right-click a row to pin or unpin that app: pinned entries get a `PINNED`
  badge and stay at the top. Unpinned apps sort by launch count and recency
  recorded in `state/launcher.json`, and search tokens also match word initials
  (`tfm` → Thunar File Manager, `vsc` → Visual Studio Code, `nf` → Neon Files).
- **Docs and keybinds** updated for the new launcher, version and themed card.
- **One-command installer now sets up the whole login.** `install.sh` installs
  Hyprland and every app the rice uses with pacman, copies configs/fonts,
  ensures the **Hyprland** session entry exists in
  `/usr/share/wayland-sessions`, and enables `ly@tty1` when no display manager
  is configured, so a fresh Arch machine can log straight into Neon Dusk.
  The README was trimmed to install and keybinds.
- **Update reminders for every device.** Devices running the dots check the
  repo's `release.conf` at Hyprland login and every four hours via
  `update-check.timer`. When GitHub has a newer version, `update-check.py`
  shows a notification with the release name and an **Update now** action that
  opens the official installer in kitty, and writes `state/update-available`
  so `SUPER + H` → About shows an update row too. The same version reminds at
  most once a day until updated; offline checks fail silently.
- **VM / external-monitor wallpaper fix.** Hyprpaper now uses the wildcard
  monitor (`*`) instead of hardcoded `eDP-1`, so the wallpaper appears on VM
  displays such as `Virtual-1` and extra monitors. Persistent workspace gifts
  use `*` too, the wallpaper gallery keeps the wildcard monitor and restarts
  hyprpaper if needed, and upgrades preserve only the saved wallpaper path
  while repairing the monitor and restarting hyprpaper inside a live session.

## v2.1.5 — Changelog moved to the repo root
([61ed7d2](https://github.com/j1rin0/dots/commit/61ed7d2b70a1808093faf4dfd308851ee3399714))

- Moved the changelog to `CHANGELOG.md` in the repository root so it appears
  directly in the GitHub file list beside `README.md`, `install.sh`, `bashrc`
  and `.gitignore`.
- Full per-update history stays below, sorted newest → oldest.

## v2.1.4 — Side-slide search typing & changelog
([33eaba0](https://github.com/j1rin0/dots/commit/33eaba08c29e540d11b1b0ce6293a2398efb8ba0))

- **Search typing now enters from the side.** Every newly typed character
  emerges from the right edge of its cell in hot pink and slides into place,
  settling into the normal text colour. An expanding underline pulse, a small
  entry streak and spark sit under the newest letter, and the caret stays solid
  while you type before blinking once you pause.
- **Changelog added** (originally in `changelog/CHANGELOG.md`, later moved to
  the repository root), linked from the README and published as a GitHub
  release.

## v2.1.3 — Festive Arch logo, gift open/close animation, livelier typing
([5b04d3e](https://github.com/j1rin0/dots/commit/5b04d3e5ebb998f7fb69dec9fd5bbc25e324c60a))

- **Festive Arch Linux fastfetch logo.** Replaced the torii gate with a
  gradient Arch “A” wearing a Santa hat with holly, strung with colourful
  lights and surrounded by ornaments and snowflakes. `theme.py` recolours
  `arch-xmas.svg` from the wallpaper palette and re-renders `arch-xmas.png`.
  The old torii artwork was removed.
- **Workspace gifts open and close.** The active workspace's present lifts its
  lid (tilted floating lid, golden glow, sun rays, sparkles and a dark cavity
  keeping the digit readable); switching away plays lid-closing frames. Works
  for both the normal pink/plum gifts and the Christmas red/green gifts.
- **Search typing glow-up.** Added spring pop, pink/amber bloom, glow halo,
  expanding underline pulse and a solid-while-typing caret.
- Regenerated gift assets and Christmas keyframes in `render-gifts.py` /
  `render-xmas.sh`; docs updated.

## v2.1.2 — Palette derived from the active wallpaper
([8359c31](https://github.com/j1rin0/dots/commit/8359c3152b7b))

- **Whole-rice auto theme.** `theme.py` samples the active wallpaper, picks
  hue families from its saturated pixels and maps them onto Neon Dusk roles.
  Blue/cyan-blue hues are folded into mint or orchid so the UI stays
  deliberately **blue-free**.
- Picking a wallpaper now updates hyprpaper and immediately re-derives the
  palette across waybar, panels, launcher, lock screen, notifications, kitty
  (reloaded with `SIGUSR1`), fastfetch/artwork, Hyprland borders/shadow, snow
  tint and desktop widgets.
- **Theme tab** shows the source wallpaper and ten palette swatches (click to
  copy), plus **Auto theme from wallpaper** to resample.
- Added `neonpalette.py` shared loader with stock Neon Dusk fallbacks and
  `palette.json` / `palette.env` state; `theme.py` gained `--print`,
  `--dry-run`, `--no-reload` and optional wallpaper-path support.
- The installer re-derives the palette after updating.

## v2.1.1 — One-command installer
([f54102c](https://github.com/j1rin0/dots/commit/f54102cdd6))

- Added `install.sh`: installs from a clone or downloads the latest `main`
  tarball with `curl`/`wget`.
- Backs up replaced files to `~/.config/neon-dusk-backup-<timestamp>`, merges
  into `~/.config/` without wiping `hypr/state`, wallpapers or the chosen
  wallpaper, installs bundled fonts and user services, adds the keyboard udev
  rule (one `sudo` prompt), and replays saved bar/Christmas state.
- Added `--no-udev` (no root/sudo, typing pop stays silent) and `--no-bashrc`
  flags plus `--help`.

## v2.1 — Chakra Petch UI, gift workspaces, desktop widgets, faster menus
([315b9bf](https://github.com/j1rin0/dots/commit/315b9bf484))

- **Chakra Petch** (six OFL weights bundled in `config/fonts/ChakraPetch/`)
  became the primary UI font for waybar, Cairo panels, welcome card, wofi and
  hyprlock; JetBrainsMono Nerd Font stays as icon fallback and terminal font.
- **Tabbed Customize guide (SUPER + H)** with Settings, System, Modules, Theme
  and About tabs, cached 16 ms panel rendering, per-character search animation
  and reopening on the same tab after a toggle.
- **Modules tab**: optional bar widgets (CPU/RAM history graphs, network speed,
  disk, keyboard layout, Bluetooth, tray) and opt-in **desktop widgets** —
  Clock, Calendar and System cards on a click-through bottom layer-shell
  surface on the desktop itself, separate from waybar, all off by default.
- **Gift-box workspaces**: numbers sit inside tiny ribbon-wrapped presents with
  idle/hover/active/empty frames, generated by `render-gifts.py`, with separate
  Christmas present artwork.
- **Continuous CPU/RAM detail charts**: stock-market-style 2-minute line charts
  with trend, now/avg/peak/low and axis, fed by the `sysstat` sampler service.
- **Lock-screen snow** (`snowlock.py` behind hyprlock) with a static-snow switch
  in the customize menu; snow follows the theme palette from the next update.
- **Welcome card** animated “what changed” screen with cached nebula,
  letter-staggered gradient title and staggered changelog rows; shown once per
  version and replayable from **About**.
- **Christmas mode** decorations expanded across bar (Santa hats, candy-stripe
  border, garland dots), wofi accents, Hyprland borders and lock greeting.

## v2.0.2 — Navigation keys silent in the typing pop
([e3a2646](https://github.com/j1rin0/dots/commit/e3a264610c))

- Modifiers, arrows, Tab, Enter, Esc, F-keys and key auto-repeat no longer
  trigger the typing pop; only printable typing clicks.

## v2.0.1 — CC0 typing pop for wofi menus
([74009e7](https://github.com/j1rin0/dots/commit/74009e77e7))

- Added a short CC0 bubble pop on every key press, only while a wofi menu or
  (later) a Cairo panel is open; silent everywhere else.
- Implemented with `keysoundd.py` + `keysound.service`, a seat-scoped evdev
  listener and the `72-input-uaccess.rules` udev rule; bundled
  `sounds/type-pop.wav`.

## v2.0 — Neon Dusk palette, 4×3 calendar, right-anchored panels
([8e64172](https://github.com/j1rin0/dots/commit/8e64172bfc))

- Replaced Tokyo Night with the **Neon Dusk** palette: dark plum base, hot
  pink, orchid, peach and mint accents — deliberately no blue.
- Direction-aware workspace slide; keymap mirrors
  [ilyamiro](https://github.com/ilyamiro)'s dots with **SUPER + Q** kept as
  close-window; added workspace switch, now-playing, clipboard, settings, focus
  timer, monitor focus, reload, screenshot and power-menu helpers.
- Added the 16-wallpaper 1920×1080 Wallhaven gallery replacing the generated
  gradients (originals archived in `wallpapers/.generated-archive/` with the
  generator script).
- Dense 4×3 year calendar with progress header; every shortcut panel drops in
  from the top-right under the bar (app launcher, calendar, info, wallpaper
  gallery, cheat sheet).
- Recoloured waybar, kitty, wofi, mako, fastfetch (torii), hyprlock and
  hyprpaper to Neon Dusk.

## v1.0 — Initial release
([978df30](https://github.com/j1rin0/dots/commit/978df30646))

- First version: Tokyo Night Hyprland dotfiles for a low-spec laptop
  (Ryzen 5 3500U · Radeon Vega 8 · 6.7 GB RAM), Lua config for Hyprland 0.57.
- Flat 38 px waybar with click-through detail panels, wofi launcher / calendar
  / wallpaper gallery / info popups, kitty, fastfetch torii banner, mako,
  hyprlock, hypridle, hyprpaper and helper scripts.
- README with install steps and manual backup/copy instructions.
