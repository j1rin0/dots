#!/usr/bin/env bash
# Neon Dusk Hyprland dotfiles — one-command installer.
#
#   curl -fsSL https://raw.githubusercontent.com/j1rin0/dots/main/install.sh | bash
#
# On Arch Linux this installs Hyprland + the apps the rice uses, copies the
# configs and fonts into ~/.config, adds the Hyprland login session and makes
# sure a display manager is enabled to show it (ly on tty1 if none is set up).
#
# Options:
#   --no-packages  skip pacman package installation
#   --no-login     skip the Hyprland login-session / display-manager setup
#   --no-udev      skip the root-owned keyboard udev rule
#   --no-bashrc    copy the shell snippet but leave ~/.bashrc untouched
#   -h, --help     show this help
set -euo pipefail

REPO_URL="https://github.com/j1rin0/dots"
TARBALL_URL="https://github.com/j1rin0/dots/archive/refs/heads/main.tar.gz"

usage() {
    cat <<EOF
Neon Dusk installer — ${REPO_URL}

Usage:
  curl -fsSL https://raw.githubusercontent.com/j1rin0/dots/main/install.sh | bash
  ./install.sh [--no-packages] [--no-login] [--no-udev] [--no-bashrc]

Options:
  --no-packages  skip installing packages with pacman
  --no-login     skip adding the Hyprland login option / enabling a display manager
  --no-udev      skip installing the keyboard udev rule (no sudo needed for it)
  --no-bashrc    leave ~/.bashrc untouched (shell snippet still copied)
  -h, --help     show this help
EOF
}

do_packages=1
do_login=1
do_udev=1
do_bashrc=1
for arg in "$@"; do
    case "$arg" in
        --no-packages) do_packages=0 ;;
        --no-login)    do_login=0 ;;
        --no-udev)     do_udev=0 ;;
        --no-bashrc)   do_bashrc=0 ;;
        -h|--help)     usage; exit 0 ;;
        *)
            echo "install.sh: unknown option: $arg" >&2
            usage >&2
            exit 2
            ;;
    esac
done

if [[ ${EUID:-$(id -u)} -eq 0 ]]; then
    echo "Run install.sh as your desktop user, not root (sudo is only used for system setup)." >&2
    exit 1
fi
if [[ -z ${HOME:-} || ! -d $HOME ]]; then
    echo "install.sh: HOME is not set or does not exist." >&2
    exit 1
fi

CONFIG="$HOME/.config"

# ---------------------------------------------------------------- sudo ------
SUDO=()
if command -v sudo >/dev/null 2>&1; then
    SUDO=(sudo)
fi
need_root() { (( ${#SUDO[@]} )) && return 0; [[ ${EUID:-$(id -u)} -eq 0 ]]; }
require_sudo() {
    if ! need_root; then
        echo "install.sh: sudo is required for packages, login setup and the udev rule." >&2
        exit 1
    fi
}

# Packages the rice needs on Arch Linux.
PACKAGES=(
    hyprland hyprpaper hyprlock hypridle hyprpolkitagent
    xdg-desktop-portal-hyprland xdg-desktop-portal-gtk
    qt5-wayland qt6-wayland
    waybar wofi kitty mako fastfetch
    thunar thunar-volman gvfs gvfs-mtp
    firefox btop pavucontrol
    imagemagick librsvg jq
    grim slurp wl-clipboard cliphist playerctl brightnessctl
    python python-cairo python-gobject python-evdev gtk-layer-shell
    pipewire pipewire-alsa pipewire-pulse pipewire-jack wireplumber libpulse
    network-manager-applet bluez bluez-utils iwd
    ttf-jetbrains-mono-nerd ttf-nerd-fonts-symbols
    papirus-icon-theme nwg-look polkit libnotify xdg-utils
)

has_display_manager() {
    local u
    [[ -e /etc/systemd/system/display-manager.service ]] && return 0
    for u in ly@tty1.service ly@tty2.service sddm.service gdm.service lightdm.service greetd.service; do
        if systemctl is-enabled --quiet "$u" 2>/dev/null ||
           systemctl is-active --quiet "$u" 2>/dev/null; then
            return 0
        fi
    done
    return 1
}

# ---------------------------------------------------------------- source ---
tmp=""
cleanup() {
    if [[ -n $tmp && -d $tmp ]]; then
        rm -rf "$tmp"
    fi
}
trap cleanup EXIT

script_dir=""
if [[ -n ${BASH_SOURCE[0]:-} && -f ${BASH_SOURCE[0]:-} ]]; then
    script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fi

repo=""
if [[ -n $script_dir && -f "$script_dir/config/hypr/hyprland.lua" ]]; then
    repo="$script_dir"
elif [[ -f "$PWD/config/hypr/hyprland.lua" && -f "$PWD/install.sh" ]]; then
    repo="$PWD"
else
    tmp="$(mktemp -d "${TMPDIR:-/tmp}/neon-dusk.XXXXXX")"
    echo "==> Downloading Neon Dusk from GitHub"
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$TARBALL_URL" | tar -xz -C "$tmp"
    elif command -v wget >/dev/null 2>&1; then
        wget -qO- "$TARBALL_URL" | tar -xz -C "$tmp"
    else
        echo "install.sh: curl or wget is required to download the repo." >&2
        exit 1
    fi
    repo="$tmp/dots-main"
    if [[ ! -f "$repo/config/hypr/hyprland.lua" ]]; then
        echo "install.sh: download did not contain the expected dots tree." >&2
        exit 1
    fi
fi

# -------------------------------------------------------------- packages ---
if (( do_packages || do_login || do_udev )); then
    require_sudo
    echo "==> Requesting administrator privileges (packages, login, udev)"
    "${SUDO[@]}" -v || {
        echo "install.sh: sudo authentication failed." >&2
        exit 1
    }
fi

if (( do_packages )); then
    if command -v pacman >/dev/null 2>&1; then
        packages=("${PACKAGES[@]}")
        if (( do_login )) && ! has_display_manager; then
            packages+=(ly)
        fi
        missing_pkgs=()
        for pkg in "${packages[@]}"; do
            pacman -Q "$pkg" >/dev/null 2>&1 || missing_pkgs+=("$pkg")
        done
        if (( ${#missing_pkgs[@]} > 0 )); then
            echo "==> Installing ${#missing_pkgs[@]} missing package(s)"
            "${SUDO[@]}" pacman -S --needed --noconfirm "${missing_pkgs[@]}"
        else
            echo "==> All required packages are already installed"
        fi
    else
        echo "==> pacman not found; skipping package install (Arch Linux expected)" >&2
    fi
fi

# ----------------------------------------------------------------- backup ---
stamp="$(date +%Y%m%d-%H%M%S)"
backup="$CONFIG/neon-dusk-backup-$stamp"
backup_ready=0
backup_file() {
    local src="$1" rel="$2"
    [[ -e $src ]] || return 0
    if (( ! backup_ready )); then
        mkdir -p "$backup"
        echo "==> Backing up current files to $backup"
        backup_ready=1
    fi
    mkdir -p "$backup/$(dirname "$rel")"
    cp -a "$src" "$backup/$rel"
}

for item in hypr waybar wofi kitty fastfetch mako; do
    backup_file "$CONFIG/$item" "config/$item"
done
backup_file "$CONFIG/fonts/ChakraPetch" "config/fonts/ChakraPetch"
backup_file "$HOME/.local/share/fonts/ChakraPetch" "local/share/fonts/ChakraPetch"
for unit in keysound.service sysstat.service update-check.service update-check.timer; do
    backup_file "$CONFIG/systemd/user/$unit" "config/systemd/user/$unit"
done
if (( do_udev )); then
    backup_file /etc/udev/rules.d/72-input-uaccess.rules "udev/72-input-uaccess.rules"
fi

# ----------------------------------------------------------------- config ---
echo "==> Installing configs into $CONFIG"
mkdir -p "$CONFIG"
# Keep the current wallpaper choice across upgrades; fresh installs get the repo default.
# Only the path is carried over so monitor-name fixes (e.g. VMs) apply.
existing_wallpaper=""
if [[ -f "$CONFIG/hypr/hyprpaper.conf" ]]; then
    existing_wallpaper="$(sed -n 's/^[[:space:]]*path[[:space:]]*=[[:space:]]*//p' "$CONFIG/hypr/hyprpaper.conf" | head -1)"
fi
for item in hypr waybar wofi kitty fastfetch mako; do
    src="$repo/config/$item"
    [[ -d $src ]] || continue
    mkdir -p "$CONFIG/$item"
    # Merge, never wipe: existing state/, wallpapers and extra files survive.
    cp -a "$src/." "$CONFIG/$item/"
done
if [[ -n $existing_wallpaper && -f "$CONFIG/hypr/hyprpaper.conf" ]]; then
    escaped_wallpaper="${existing_wallpaper//&/\\&}"
    sed -i "s|^[[:space:]]*path[[:space:]]*=.*|    path = $escaped_wallpaper|" \
        "$CONFIG/hypr/hyprpaper.conf"
fi

# The rice is personal to /home/yuri; retarget text configs for other homes.
if [[ $HOME != /home/yuri ]]; then
    escaped_home="${HOME//&/\\&}"
    for item in hypr waybar wofi kitty fastfetch mako; do
        [[ -d $CONFIG/$item ]] || continue
        while IFS= read -r -d '' file; do
            sed -i "s|/home/yuri|$escaped_home|g" "$file"
        done < <(grep -rlIZ --exclude-dir=wallpapers --exclude='*.png' --exclude='*.jpg' \
                    --exclude='*.wav' '/home/yuri' "$CONFIG/$item" 2>/dev/null || true)
    done
fi

# ------------------------------------------------------------------ fonts ---
if [[ -d "$repo/config/fonts/ChakraPetch" ]]; then
    echo "==> Installing Chakra Petch fonts"
    for dest in "$CONFIG/fonts/ChakraPetch" "$HOME/.local/share/fonts/ChakraPetch"; do
        mkdir -p "$dest"
        cp -a "$repo/config/fonts/ChakraPetch/." "$dest/"
    done
    if command -v fc-cache >/dev/null 2>&1; then
        fc-cache -f >/dev/null 2>&1 || true
    else
        echo "    fc-cache not found; fontconfig will refresh on next login."
    fi
fi

# ----------------------------------------------------------------- bashrc ---
if (( do_bashrc )); then
    echo "==> Installing shell snippet"
    backup_file "$HOME/.bashrc" ".bashrc"
    backup_file "$CONFIG/neon-dusk/bashrc" "config/neon-dusk/bashrc"
    if [[ ! -e "$HOME/.bashrc" ]]; then
        install -m 644 "$repo/bashrc" "$HOME/.bashrc"
    else
        mkdir -p "$CONFIG/neon-dusk"
        install -m 644 "$repo/bashrc" "$CONFIG/neon-dusk/bashrc"
        if ! grep -q 'neon-dusk/bashrc' "$HOME/.bashrc" 2>/dev/null; then
            cat >>"$HOME/.bashrc" <<'RC'

# Neon Dusk shell extras
[[ -r "$HOME/.config/neon-dusk/bashrc" ]] && source "$HOME/.config/neon-dusk/bashrc"
RC
        fi
    fi
fi

# Reapply saved toggle state so upgrades do not reset the bar layout, opacity
# or Christmas styling. Safe when no state files exist yet (defaults are used).
if command -v python3 >/dev/null 2>&1 && [[ -f "$CONFIG/hypr/scripts/bar-apply.py" ]]; then
    echo "==> Reapplying saved bar and theme state"
    python3 "$CONFIG/hypr/scripts/bar-apply.py" >/dev/null 2>&1 || true
fi
if [[ -x "$CONFIG/hypr/scripts/theme.py" ]]; then
    echo "==> Syncing palette with the current wallpaper"
    "$CONFIG/hypr/scripts/theme.py" --quiet >/dev/null 2>&1 || true
fi
if [[ -f "$CONFIG/hypr/scripts/render-xmas.sh" ]]; then
    bash "$CONFIG/hypr/scripts/render-xmas.sh" >/dev/null 2>&1 || true
fi

# If installing from inside a running Hyprland session, restart hyprpaper so
# the wildcard monitor config and saved wallpaper apply without a relogin.
if command -v hyprctl >/dev/null 2>&1 && command -v hyprpaper >/dev/null 2>&1 &&
   hyprctl monitors >/dev/null 2>&1; then
    echo "==> Restarting hyprpaper to apply the wallpaper config"
    pkill -x hyprpaper >/dev/null 2>&1 || true
    for _ in $(seq 1 20); do
        pgrep -x hyprpaper >/dev/null 2>&1 || break
        sleep 0.05
    done
    setsid hyprpaper >/dev/null 2>&1 </dev/null &
fi

# ---------------------------------------------------------------- systemd ---
echo "==> Installing user services"
mkdir -p "$CONFIG/systemd/user" \
         "$CONFIG/systemd/user/default.target.wants" \
         "$CONFIG/systemd/user/timers.target.wants"
for unit in keysound.service sysstat.service; do
    src="$repo/config/systemd/user/$unit"
    [[ -f $src ]] || continue
    install -m 644 "$src" "$CONFIG/systemd/user/$unit"
    ln -sfn "../$unit" "$CONFIG/systemd/user/default.target.wants/$unit"
done
for unit in update-check.service update-check.timer; do
    src="$repo/config/systemd/user/$unit"
    [[ -f $src ]] || continue
    install -m 644 "$src" "$CONFIG/systemd/user/$unit"
done
ln -sfn "../update-check.timer" "$CONFIG/systemd/user/timers.target.wants/update-check.timer"
if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
    systemctl --user daemon-reload
    for unit in keysound.service sysstat.service; do
        if ! systemctl --user enable --now "$unit" >/dev/null 2>&1; then
            echo "    Could not start $unit yet; it will start after the next login."
        fi
    done
    systemctl --user enable --now update-check.timer >/dev/null 2>&1 || true
else
    echo "    User services enabled for next login."
fi

# ------------------------------------------------------------------- udev ---
if (( do_udev )); then
    rule_src="$repo/config/udev/72-input-uaccess.rules"
    rule_dst=/etc/udev/rules.d/72-input-uaccess.rules
    if [[ -f $rule_src ]]; then
        echo "==> Installing keyboard udev rule"
        if [[ -e $rule_dst ]]; then
            backup_file "$rule_dst" "udev/72-input-uaccess.rules"
        fi
        if "${SUDO[@]}" install -Dm644 "$rule_src" "$rule_dst"; then
            "${SUDO[@]}" udevadm control --reload >/dev/null 2>&1 || true
            "${SUDO[@]}" udevadm trigger --subsystem-match=input >/dev/null 2>&1 || true
        else
            echo "    udev rule was not installed; typing pop needs it." >&2
        fi
    fi
fi

# ------------------------------------------------------------------ login ---
setup_login() {
    echo "==> Setting up Hyprland login option"
    local sessions=/usr/share/wayland-sessions
    if [[ ! -f "$sessions/hyprland.desktop" ]]; then
        echo "    Adding /usr/share/wayland-sessions/hyprland.desktop"
        local wdir
        wdir="$(mktemp -d "${TMPDIR:-/tmp}/neon-dusk-login.XXXXXX")"
        cat > "$wdir/neon-dusk-session" <<'SH'
#!/bin/sh
export XDG_SESSION_TYPE=wayland
export XDG_CURRENT_DESKTOP=Hyprland
export XDG_SESSION_DESKTOP=Hyprland
if command -v start-hyprland >/dev/null 2>&1; then
    exec start-hyprland "$@"
fi
exec Hyprland "$@"
SH
        cat > "$wdir/hyprland.desktop" <<'DESKTOP'
[Desktop Entry]
Name=Hyprland
Comment=Hyprland with Neon Dusk dotfiles
Exec=/usr/local/bin/neon-dusk-session
Type=Application
DesktopNames=Hyprland
Keywords=tiling;wayland;compositor;
DESKTOP
        "${SUDO[@]}" install -Dm755 "$wdir/neon-dusk-session" /usr/local/bin/neon-dusk-session
        "${SUDO[@]}" install -Dm644 "$wdir/hyprland.desktop" "$sessions/hyprland.desktop"
        rm -rf "$wdir"
    else
        echo "    Hyprland session entry is ready ($sessions/hyprland.desktop)"
    fi

    if ! has_display_manager; then
        if command -v ly-dm >/dev/null 2>&1 || [[ -x /usr/bin/ly-dm ]]; then
            echo "    Enabling ly login screen on tty1"
            "${SUDO[@]}" systemctl enable ly@tty1.service >/dev/null
            "${SUDO[@]}" systemctl disable getty@tty1.service >/dev/null 2>&1 || true
        else
            echo "    No display manager found. Install one (e.g. sudo pacman -S ly)" >&2
            echo "    and enable ly@tty1.service to get the login screen." >&2
        fi
    fi
}
if (( do_login )); then
    setup_login
fi

# ------------------------------------------------------------------ check ---
echo "==> Checking runtime"
missing=()
for cmd in start-hyprland Hyprland hyprctl waybar wofi kitty hyprpaper hyprlock hypridle fastfetch python3; do
    command -v "$cmd" >/dev/null 2>&1 || missing+=("$cmd")
done
if (( ${#missing[@]} > 0 )); then
    echo "    Missing commands: ${missing[*]}"
fi
if command -v python3 >/dev/null 2>&1; then
    missing_py=()
    python3 -c 'import cairo' >/dev/null 2>&1 || missing_py+=(python-cairo)
    python3 -c 'import gi' >/dev/null 2>&1 || missing_py+=(python-gobject)
    python3 -c 'import evdev' >/dev/null 2>&1 || missing_py+=(python-evdev)
    python3 -c 'import gi; gi.require_version("Gtk","3.0"); gi.require_version("GtkLayerShell","0.1"); from gi.repository import Gtk, GtkLayerShell' >/dev/null 2>&1 || missing_py+=(gtk-layer-shell)
    if (( ${#missing_py[@]} > 0 )); then
        echo "    Missing Python modules: ${missing_py[*]}"
    fi
fi

echo
echo "Neon Dusk installed."
if (( do_login )); then
    echo "Log out (or reboot) and pick Hyprland on the login screen."
fi
echo "Already in Hyprland? Press SUPER + R to reload. SUPER + H opens settings."
if (( backup_ready )); then
    echo "Previous files were backed up to: $backup"
fi
if (( ! do_udev )); then
    echo "udev skipped (--no-udev): the typing pop stays silent until the rule is installed."
fi
