#!/usr/bin/env python3
"""Recover Asako's Michiru TUN when one of its relay paths gets stuck.

hk-direct and hk-us share Michiru's address and port. Only one of them hanging
means a stuck multiplexed session; both failing means an outage or an IP block,
where reconnecting cannot help and may prolong the block.
"""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import time


CURL = os.environ.get("ASAKO_CURL", "curl")
SS = os.environ.get("ASAKO_SS", "ss")
SYSTEMCTL = os.environ.get("ASAKO_SYSTEMCTL", "systemctl")
RECOVER_UNIT = "asako-proxy-hk-recover.service"
RELAY_PORT = "10087"
# Kept across watchdog restarts (each recovery restarts it), cleared on reboot.
STAMP = Path(os.environ.get("RUNTIME_DIRECTORY", "/run/asako-hk-watchdog")) / "last-recovery"
INTERVAL = 30
FAILURES = 3
COOLDOWN = 600
# IP literals keep DNS out of the result. Routing in android-profiles.py sends
# the first two through hk-direct and the GeoIP-US address through hk-us.
PROBES = {
    "cloudflare": "https://1.1.1.1/",
    "sachi": "https://100.64.0.1/",
    "us": "https://8.8.8.8/",
}


def probe(url):
    # Any HTTP response proves the path. The TUN accepts TCP locally, so a
    # completed connect proves nothing. Certificates do not cover sachi's IP.
    return subprocess.run(
        [CURL, "-q", "--insecure", "--silent", "--noproxy", "*", "--max-time", "8",
         "--output", os.devnull, url],
    ).returncode == 0


def probe_all():
    with ThreadPoolExecutor(len(PROBES)) as pool:
        return dict(zip(PROBES, pool.map(probe, PROBES.values())))


def stuck_path(up):
    if up["us"] and not up["cloudflare"] and not up["sachi"]:
        return "hk-direct"
    # hk-us exits through sachi, so blame the session only if sachi is reachable.
    if up["sachi"] and not up["us"]:
        return "hk-us"
    return None


def cooling_down(now):
    return STAMP.exists() and now - float(STAMP.read_text(encoding="ascii")) < COOLDOWN


def recover(path, now):
    print(f"{path} stuck for {FAILURES} checks; restarting the Michiru TUN. Relay sockets:", flush=True)
    subprocess.run([SS, "-tino", "dport", "=", f":{RELAY_PORT}"])
    STAMP.write_text(str(now), encoding="ascii")
    # Recovery stops the TUN, and with it this service, so it runs in its own unit.
    subprocess.run([SYSTEMCTL, "start", "--no-block", RECOVER_UNIT], check=True)


def main():
    previous, count = None, 0
    while True:
        time.sleep(INTERVAL)
        path = stuck_path(probe_all())
        count = count + 1 if path and path == previous else int(path is not None)
        previous = path
        if path:
            print(f"{path} not responding ({count}/{FAILURES})", flush=True)
        now = time.monotonic()
        if count >= FAILURES and not cooling_down(now):
            recover(path, now)
            previous, count = None, 0


if __name__ == "__main__":
    main()
