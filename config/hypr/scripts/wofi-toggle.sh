#!/usr/bin/env bash
# Toggle a wofi menu: the same key that opens it closes it.
# Usage: wofi-toggle.sh <state-name> <command...>
set -euo pipefail

[[ $# -ge 2 ]] || { echo "usage: $0 <state-name> <command...>" >&2; exit 2; }

name=$1
shift
state="${XDG_RUNTIME_DIR:-/tmp}/hypr-wofi-$name.pid"

if [[ -f $state ]]; then
    pid="$(cat "$state" 2>/dev/null || true)"
    if [[ -n ${pid:-} && $pid =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        for _ in $(seq 1 20); do
            kill -0 "$pid" 2>/dev/null || break
            sleep 0.03
        done
        kill -9 "$pid" 2>/dev/null || true
        rm -f "$state"
        exit 0
    fi
    rm -f "$state"
fi

"$@" &
pid=$!
echo "$pid" >"$state"
wait "$pid" 2>/dev/null || true
rm -f "$state"
