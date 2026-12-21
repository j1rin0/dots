#!/usr/bin/env python3
"""Play a soft pop for each key press, but only while a menu is open.

Menus are the neonpanel app launcher + menus (customize, widgets, settings)
and the remaining wofi pickers. The sound (`sounds/type-pop.wav`) is a CC0
"Bubble Pop UI" clip by
el_boss, downloaded from StoryCut's public-domain pop pack (source Freesound
669918).

Listens on the local keyboard event devices. `/dev/input/event*` is readable by
the seat user through the udev uaccess rule in
`/etc/udev/rules.d/72-input-uaccess.rules`; without that rule the daemon exits.

Run with `--test` to play the sound once and exit.
"""
import os
import select
import struct
import subprocess
import sys
import time

SOUND = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sounds", "type-pop.wav")
SOUND = os.path.normpath(SOUND)
PLAYER = "/usr/sbin/pw-play"
EVENT = struct.Struct("llHHi")
EV_KEY = 1
MIN_GAP = 0.045  # seconds between pops
# Text keys only: letters, digits, punctuation, space, enter, tab, backspace.
TEXT_KEYS = (
    set(range(2, 14))          # 1..0 - =
    | {14, 15, 28}             # backspace, tab, enter
    | set(range(16, 28))       # q..p [ ]
    | set(range(30, 42))       # a..l ; ' `
    | set(range(43, 54))       # \ z..m , . /
    | {57}                     # space
)


def wofi_open() -> bool:
    """True while a wofi or neonpanel menu is on screen."""
    try:
        entries = os.scandir("/proc")
    except OSError:
        return False
    with entries:
        for entry in entries:
            if not entry.name.isdigit():
                continue
            try:
                with open(f"/proc/{entry.name}/comm", "r", encoding="utf-8") as handle:
                    if handle.read().strip() == "wofi":
                        return True
            except OSError:
                pass
            try:
                with open(f"/proc/{entry.name}/cmdline", "rb") as handle:
                    if b"neonpanel.py" in handle.read():
                        return True
            except OSError:
                continue
    return False


def play() -> None:
    if not os.path.exists(SOUND):
        return
    debug = os.environ.get("KEYSOUND_DEBUG")
    if debug:
        print("pop", flush=True)
    # Reap players that already finished so fast typing cannot leave zombies.
    while True:
        try:
            pid, _ = os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            break
        if pid == 0:
            break
    try:
        subprocess.Popen(
            [PLAYER, "--volume=0.85", SOUND],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError:
        pass


def devices():
    """Open every readable keyboard event device (internal + USB)."""
    paths = set()
    by_path = "/dev/input/by-path"
    try:
        for name in os.listdir(by_path):
            if name.endswith("-event-kbd"):
                paths.add(os.path.realpath(os.path.join(by_path, name)))
    except OSError:
        pass
    if not paths:
        paths.update(
            os.path.join("/dev/input", name)
            for name in os.listdir("/dev/input")
            if name.startswith("event")
        )
    opened = {}
    for path in sorted(paths):
        try:
            opened[os.open(path, os.O_RDONLY | os.O_NONBLOCK)] = path
        except OSError:
            continue
    return opened


def main() -> int:
    if not os.path.exists(SOUND):
        print(f"missing sound: {SOUND}", file=sys.stderr)
        return 1
    if "--test" in sys.argv:
        play()
        time.sleep(0.4)
        return 0

    fds = devices()
    if "--device" in sys.argv:
        # Debug hook: read events from a FIFO instead of real keyboards.
        path = sys.argv[sys.argv.index("--device") + 1]
        fds[os.open(path, os.O_RDONLY)] = path
    if not fds:
        print("no readable keyboard devices; check /etc/udev/rules.d/72-input-uaccess.rules", file=sys.stderr)
        return 1

    last = 0.0
    while True:
        try:
            ready, _, _ = select.select(list(fds), [], [], 5)
        except InterruptedError:
            continue
        if not ready:
            # Re-scan occasionally so a replugged keyboard keeps working.
            for fd in fds:
                os.close(fd)
            fds = devices()
            if not fds:
                return 1
            continue
        for fd in ready:
            try:
                data = os.read(fd, EVENT.size * 64)
            except OSError:
                try:
                    os.close(fd)
                except OSError:
                    pass
                fds.pop(fd, None)
                continue
            for offset in range(0, len(data) - EVENT.size + 1, EVENT.size):
                _, _, kind, code, value = EVENT.unpack_from(data, offset)
                if kind != EV_KEY or value != 1 or code not in TEXT_KEYS:
                    continue
                now = time.monotonic()
                if now - last < MIN_GAP:
                    continue
                if wofi_open():
                    last = now
                    play()


if __name__ == "__main__":
    raise SystemExit(main())
