#!/usr/bin/env python3
"""Remind this device when a newer Neon Dusk update is published on GitHub.

The installed release is read from release.conf next to this script.  Every
check downloads the same file from the repository's main branch and compares
the version numbers.  When the repo is ahead, the newer version is cached in
state/update-available for the Customize -> About tab, and a desktop
notification is shown (at most once a day for the same version, until this
device catches up).  Clicking "Update now" opens a terminal running update.sh.

Run by Hyprland at login and by the update-check.timer user timer.  Missing
network access is ignored silently and retried on the next run.
"""
import argparse
import fcntl
import json
import os
import re
import stat
import subprocess
import sys
import time
import urllib.request

REMOTE_URL = (
    "https://raw.githubusercontent.com/j1rin0/dots/main/"
    "config/hypr/scripts/release.conf"
)
HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL_RELEASE = os.path.join(HERE, "release.conf")
REMIND_SECONDS = 24 * 60 * 60
NOTIFY_TIMEOUT = 20


def state_dir():
    return os.path.join(
        os.path.expanduser("~"), ".config", "hypr", "state"
    )


def read_lines(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read().splitlines()
    except OSError:
        return []


def parse_release(text):
    info = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key in ("RELEASE_VERSION", "RELEASE_NAME") and value:
            info[key] = value
    return info


def local_release():
    info = parse_release("\n".join(read_lines(LOCAL_RELEASE)))
    return info.get("RELEASE_VERSION", "0"), info.get("RELEASE_NAME", "Neon Dusk")


def fetch_remote():
    path = os.environ.get("NEON_DUSK_RELEASE_FILE", "").strip()
    if path:
        with open(path, "r", encoding="utf-8") as handle:
            return parse_release(handle.read())
    url = os.environ.get("NEON_DUSK_RELEASE_URL", REMOTE_URL).strip()
    sep = "&" if "?" in url else "?"
    request = urllib.request.Request(
        f"{url}{sep}t={int(time.time())}",
        headers={
            "User-Agent": "neon-dusk-update-check",
            "Cache-Control": "no-cache",
        },
    )
    with urllib.request.urlopen(request, timeout=8) as response:
        return parse_release(response.read().decode("utf-8", "replace"))


def version_key(version):
    numbers = [int(part) for part in re.findall(r"\d+", version)]
    return tuple(numbers) if numbers else (0,)


def is_newer(remote, local):
    left, right = version_key(remote), version_key(local)
    width = max(len(left), len(right))
    left += (0,) * (width - len(left))
    right += (0,) * (width - len(right))
    return left > right


def write_atomic(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = f"{path}.tmp.{os.getpid()}"
    with open(temp, "w", encoding="utf-8") as handle:
        handle.write(text)
    os.replace(temp, path)


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def session_env():
    env = os.environ.copy()
    runtime = env.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    env["XDG_RUNTIME_DIR"] = runtime
    if not env.get("DBUS_SESSION_BUS_ADDRESS"):
        bus = os.path.join(runtime, "bus")
        if os.path.exists(bus):
            env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={bus}"
    if not env.get("WAYLAND_DISPLAY"):
        try:
            for name in sorted(os.listdir(runtime)):
                if not name.startswith("wayland-") or name.endswith(".lock"):
                    continue
                full = os.path.join(runtime, name)
                if stat.S_ISSOCK(os.stat(full).st_mode):
                    env["WAYLAND_DISPLAY"] = name
                    break
        except OSError:
            pass
    return env


def launch_update(env):
    script = os.path.join(HERE, "update.sh")
    if not os.access(script, os.X_OK):
        return
    try:
        subprocess.Popen(
            [script],
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError:
        pass


def remind(remote_version, remote_name, env):
    state = state_dir()
    remind_file = os.path.join(state, "update-reminder.json")
    now = int(time.time())
    previous = read_json(remind_file)
    if (
        previous.get("version") == remote_version
        and isinstance(previous.get("notified"), (int, float))
        and now - previous["notified"] < REMIND_SECONDS
    ):
        return

    title = f"Update available — v{remote_version}"
    body = (
        f"{remote_name} is out. Click to update, or run:\n"
        "curl -fsSL https://raw.githubusercontent.com/j1rin0/dots/main/"
        "install.sh | bash"
    )
    command = [
        "notify-send",
        "-a", "Neon Dusk",
        "-i", "system-software-update",
        "-u", "normal",
        "-t", "15000",
        "--action=default=Update now",
        "--wait",
        title,
        body,
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            env=env,
            timeout=NOTIFY_TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError):
        return
    if result.returncode != 0:
        return

    write_atomic(
        remind_file,
        json.dumps({"version": remote_version, "notified": now}) + "\n",
    )
    if result.stdout.strip() == "default":
        launch_update(env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()

    state = state_dir()
    os.makedirs(state, exist_ok=True)
    lock_path = os.path.join(state, ".update-check.lock")
    try:
        lock = open(lock_path, "w", encoding="utf-8")
    except OSError:
        return 0
    try:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lock.close()
        return 0

    try:
        local_version, _ = local_release()
        try:
            remote = fetch_remote()
        except Exception:
            return 0
        remote_version = remote.get("RELEASE_VERSION", "")
        remote_name = remote.get("RELEASE_NAME", "Neon Dusk")
        if not remote_version:
            return 0

        alert_file = os.path.join(state, "update-available")
        remind_file = os.path.join(state, "update-reminder.json")
        if is_newer(remote_version, local_version):
            write_atomic(
                alert_file,
                f"{remote_version}\n{remote_name}\n",
            )
            remind(remote_version, remote_name, session_env())
        else:
            for path in (alert_file, remind_file):
                try:
                    os.remove(path)
                except OSError:
                    pass
        return 0
    finally:
        lock.close()


if __name__ == "__main__":
    sys.exit(main())
