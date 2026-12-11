#
# ~/.bashrc
#

# If not running interactively, don't do anything
[[ $- != *i* ]] && return

alias ls='ls --color=auto'
alias grep='grep --color=auto'
PS1='[\u@\h \W]\$ '

# ── Tokyo Night fastfetch (Hyprland only, once per terminal) ──────────
if [[ $- == *i* ]] && [[ -n ${HYPRLAND_INSTANCE_SIGNATURE:-} ]] && [[ -z ${FASTFETCH_SHOWN:-} ]] && command -v fastfetch >/dev/null; then
    fastfetch
    export FASTFETCH_SHOWN=1
fi
