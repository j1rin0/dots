#!/usr/bin/env python3
"""Tiny CPU/RAM history sampler for the bar panels and optional bar graphs.

Every 3 s it appends a (cpu%, ram%) pair to a 40-sample ring buffer in
$XDG_RUNTIME_DIR/hypr-sysstat, i.e. the last two minutes.  The file is written
atomically so the readers (sysinfo.sh, sparkline.py, bar-stats.sh) never see a
half-written line.  Runs as the `sysstat.service` user unit.
"""
import os
import signal
import sys
import time

INTERVAL = 3
KEEP = 40


def runtime_file(name):
    base = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
    return os.path.join(base, name)


OUT = runtime_file("hypr-sysstat")


def cpu_times():
    with open("/proc/stat", encoding="ascii") as handle:
        fields = handle.readline().split()
    values = [int(x) for x in fields[1:9]]
    idle = values[3] + values[4]  # idle + iowait
    return sum(values), idle


def ram_percent():
    total = available = None
    with open("/proc/meminfo", encoding="ascii") as handle:
        for line in handle:
            if line.startswith("MemTotal:"):
                total = int(line.split()[1])
            elif line.startswith("MemAvailable:"):
                available = int(line.split()[1])
            if total is not None and available is not None:
                break
    if not total:
        return 0
    return round((total - available) * 100 / total)


def write_samples(samples):
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="ascii") as handle:
        for cpu, ram in samples:
            handle.write(f"{cpu} {ram}\n")
    os.replace(tmp, OUT)


def main():
    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)

    samples = []
    previous = None
    while running:
        total, idle = cpu_times()
        if previous is not None:
            total_delta = total - previous[0]
            idle_delta = idle - previous[1]
            cpu = 0
            if total_delta > 0:
                cpu = round((total_delta - idle_delta) * 100 / total_delta)
            cpu = max(0, min(100, cpu))
            samples.append((cpu, ram_percent()))
            if len(samples) > KEEP:
                samples = samples[-KEEP:]
            write_samples(samples)
        previous = (total, idle)

        # Sleep in small slices so SIGTERM from systemd is handled promptly.
        for _ in range(INTERVAL * 10):
            if not running:
                break
            time.sleep(0.1)

    return 0


if __name__ == "__main__":
    sys.exit(main())
