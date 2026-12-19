#!/usr/bin/env bash
# Neon Dusk Hyprland dotfiles — one-command installer.
#
#   curl -fsSL https://raw.githubusercontent.com/j1rin0/dots/main/install.sh | bash
#
# or from a clone:
#
#   ./install.sh
#
# Options:
#   --no-udev     skip the root-owned udev rule (no sudo needed)
#   --no-bashrc   copy the shell snippet but leave ~/.bashrc untouched
#   -h, --help    show this help
set -euo pipefail

REPO_URL="https://github.com/j1rin0/dots"
TARBALL_URL="https://github.com/j1rin0/dots/archive/refs/heads/main.tar.gz"

usage() {
    cat <<EOF
Neon Dusk installer — ${REPO_URL}

Usage:
  curl -fsSL https://raw.githubusercontent.com/j1rin0/dots/main/install.sh | bash
  ./install.sh [--no-udev] [--no-bashrc]

Options:
  --no-udev     skip installing the keyboard udev rule (no sudo prompt)
  --no-bashrc   leave ~/.bashrc untouched (shell snippet still copied)
  -h, --help    show this help
EOF
}

do_udev=1
do_bashrc=1
for arg in "$@"; do
    case "$arg" in
        --no-udev)   do_udev=0 ;;
        --no-bashrc) do_bashrc=0 ;;
        -h|--help)   usage; exit 0 ;;
        *)
            echo "install.sh: unknown option: $arg" >&2
            usage >&2
            exit 2
            ;;
    esac
done

if [[ ${EUID:-$(id -u)} -eq 0 ]]; then
    echo "Run install.sh as your desktop user, not root (sudo is only used for the udev rule)." >&2
    exit 1
fi
if [[ -z ${HOME:-} || ! -d $HOME ]]; then
    echo "install.sh: HOME is not set or does not exist." >&2
    exit 1
fi

CONFIG="$HOME/.config"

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
backup_file "$CONFIG/systemd/user/keysound.service" "config/systemd/user/keysound.service"
backup_file "$CONFIG/systemd/user/sysstat.service" "config/systemd/user/sysstat.service"
if (( do_udev )); then
    backup_file /etc/udev/rules.d/72-input-uaccess.rules "udev/72-input-uaccess.rules"
fi

# ----------------------------------------------------------------- config ---
echo "==> Installing configs into $CONFIG"
mkdir -p "$CONFIG"
# Keep the current wallpaper choice across upgrades; fresh installs get the repo default.
existing_hyprpaper=""
if [[ -f "$CONFIG/hypr/hyprpaper.conf" ]]; then
    existing_hyprpaper="$(cat "$CONFIG/hypr/hyprpaper.conf")"
fi
for item in hypr waybar wofi kitty fastfetch mako; do
    src="$repo/config/$item"
    [[ -d $src ]] || continue
    mkdir -p "$CONFIG/$item"
    # Merge, never wipe: existing state/, wallpapers and extra files survive.
    cp -a "$src/." "$CONFIG/$item/"
done
if [[ -n $existing_hyprpaper ]]; then
    printf '%s\n' "$existing_hyprpaper" > "$CONFIG/hypr/hyprpaper.conf"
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

# ---------------------------------------------------------------- systemd ---
echo "==> Installing user services"
mkdir -p "$CONFIG/systemd/user"
for unit in keysound.service sysstat.service; do
    src="$repo/config/systemd/user/$unit"
    [[ -f $src ]] || continue
    install -m 644 "$src" "$CONFIG/systemd/user/$unit"
done
if command -v systemctl >/dev/null 2>&1 && systemctl --user show-environment >/dev/null 2>&1; then
    systemctl --user daemon-reload
    for unit in keysound.service sysstat.service; do
        if ! systemctl --user enable --now "$unit" >/dev/null 2>&1; then
            echo "    Could not start $unit yet; run 'systemctl --user enable --now $unit' after login."
        fi
    done
else
    echo "    systemd user session not reachable yet; enable after login:"
    echo "    systemctl --user enable --now keysound.service sysstat.service"
fi

# ------------------------------------------------------------------- udev ---
if (( do_udev )); then
    rule_src="$repo/config/udev/72-input-uaccess.rules"
    rule_dst=/etc/udev/rules.d/72-input-uaccess.rules
    if [[ -f $rule_src ]]; then
        echo "==> Installing keyboard udev rule (sudo)"
        if [[ -e $rule_dst ]]; then
            backup_file "$rule_dst" "udev/72-input-uaccess.rules"
        fi
        if command -v sudo >/dev/null 2>&1; then
            if sudo -v && sudo install -Dm644 "$rule_src" "$rule_dst"; then
                sudo udevadm control --reload >/dev/null 2>&1 || true
                sudo udevadm trigger --subsystem-match=input >/dev/null 2>&1 || true
            else
                echo "    udev rule was not installed; typing pop needs it." >&2
            fi
        elif [[ -w /etc/udev/rules.d ]]; then
            install -Dm644 "$rule_src" "$rule_dst"
            udevadm control --reload >/dev/null 2>&1 || true
            udevadm trigger --subsystem-match=input >/dev/null 2>&1 || true
        else
            echo "    sudo not found; skipping udev rule." >&2
        fi
    fi
fi

# ------------------------------------------------------------------ check ---
echo "==> Checking runtime"
missing=()
for cmd in Hyprland hyprctl waybar wofi kitty hyprpaper hyprlock hypridle fastfetch python3; do
    command -v "$cmd" >/dev/null 2>&1 || missing+=("$cmd")
done
if (( ${#missing[@]} > 0 )); then
    echo "    Missing commands: ${missing[*]}"
    echo "    Arch: sudo pacman -S hyprland waybar wofi kitty hyprpaper hyprlock hypridle fastfetch python"
fi
if command -v python3 >/dev/null 2>&1; then
    missing_py=()
    for mod in cairo gi evdev; do
        python3 -c "import $mod" >/dev/null 2>&1 || missing_py+=("$mod")
    done
    if (( ${#missing_py[@]} > 0 )); then
        echo "    Missing Python modules: ${missing_py[*]} (Arch: python-cairo python-gobject python-evdev gtk-layer-shell)"
    fi
fi

echo
echo "Neon Dusk installed. Log out and back in, or run: hyprctl reload"
echo "Press SUPER + H to open the customize guide."
if (( backup_ready )); then
    echo "Previous files were backed up to: $backup"
fi
if (( ! do_udev )); then
    echo "udev skipped (--no-udev): the typing pop stays silent until the rule is installed."
fi
