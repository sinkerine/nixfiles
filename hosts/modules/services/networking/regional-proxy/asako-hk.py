#!/usr/bin/env python3
"""Render Asako's HK TUN config from its root-only runtime profile."""

import importlib.util
import ipaddress
import json
import os
from pathlib import Path
import socket
import tempfile
import sys


CACHE_FILE = "/var/lib/asako-hk/cache.db"


def hysteria2(outbound, settings, certificate):
    """Replace a Michiru VLESS outbound, keeping its tag and server address."""
    password = settings["direct_password" if outbound["tag"].startswith("hk-direct") else "us_password"]
    return {
        "type": "hysteria2", "tag": outbound["tag"],
        "server": outbound["server"], "server_port": settings["port"],
        "password": password,
        "obfs": {"type": "salamander", "password": settings["obfs_password"]},
        "tls": {"enabled": True, "server_name": "michiru-hy2", "alpn": ["h3"],
                "certificate": certificate.splitlines()},
    }


def render(profile_path, hysteria2_path, certificate_path, android_profiles_path):
    spec = importlib.util.spec_from_file_location("asako_android_profiles", android_profiles_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with open(profile_path, encoding="utf-8") as source:
        profile = json.load(source)
    config = module.hk_profile(profile)
    with open(hysteria2_path, encoding="utf-8") as source:
        settings = json.load(source)
    certificate = Path(certificate_path).read_text(encoding="ascii")
    config["outbounds"] = [
        hysteria2(outbound, settings, certificate) if outbound["type"] == "vless" else outbound
        for outbound in config["outbounds"]
    ]
    config["experimental"] = {"cache_file": {"enabled": True, "path": CACHE_FILE}}
    # Asako does not enroll an embedded Tailscale endpoint; Michiru's hk-direct
    # relay already forwards tailnet IPv4/IPv6 CIDRs onto its own tailscale0.
    config.pop("endpoints", None)
    for rule in config["route"]["rules"]:
        if rule.get("outbound") == "tailscale":
            rule["outbound"] = "hk-direct"
    # LAN DNS can bypass the TUN on Linux. Recover HTTP/TLS hostnames before
    # domain rules so home-service and manual US overrides still take effect.
    config["route"]["rules"].insert(0, {"action": "sniff"})
    # System /etc/resolv.conf points exclusively at the TUN peer (198.18.0.2)
    # while sing-box-hk-tun is active so LAN/ISP DNS cannot poison lookups.
    # Using type="local" here would loop back into the TUN; query a direct
    # public CN resolver instead.
    config["dns"]["servers"] = [
        {"type": "udp", "tag": "local-dns", "server": "223.5.5.5", "detour": "direct"}
        if server.get("tag") == "local-dns" else server
        for server in config["dns"].get("servers", [])
        if server.get("tag") != "bootstrap"
    ]
    config["route"]["default_domain_resolver"] = "local-dns"
    config["inbounds"][0]["interface_name"] = "singtun-hk0"
    config["inbounds"][0]["address"] = ["198.18.0.1/30", "fdfe:dcba:9876::1/126"]
    tailnet_ipv6 = ipaddress.ip_network("fd7a:115c:a1e0::/48")
    # Route all IPv4 plus only the tailnet IPv6 prefix through the HK TUN.
    # Michiru's US exit rejects IPv6 and direct IPv6 fails on IPv4-only Wi-Fi;
    # advertising ::/0 on the TUN makes the local TCP stack accept global IPv6
    # connections (defeating Happy Eyeballs) before upstream closes them.
    config["inbounds"][0]["route_address"] = ["0.0.0.0/0", str(tailnet_ipv6)]
    excluded_addresses = [
        "10.0.0.0/8", "127.0.0.0/8", "169.254.0.0/16",
        "172.16.0.0/12", "192.168.0.0/16",
    ]
    # With strict TUN routing, explicitly bypass every resolved relay address
    # plus the pinned dual-stack Michiru relay addresses; otherwise the relay
    # connection itself can be captured by its TUN.
    relay_addresses = {
        ipaddress.ip_address(result[4][0].split("%", 1)[0])
        for result in socket.getaddrinfo(
            profile["host"], int(profile["port"]), type=socket.SOCK_STREAM
        )
    }
    relay_addresses.update({
        ipaddress.ip_address(module.MICHIRU_PROXY_HOST),
        ipaddress.ip_address(module.MICHIRU_PROXY_HOST_V6),
    })
    excluded_addresses.extend(
        f"{address}/{32 if address.version == 4 else 128}"
        for address in sorted(relay_addresses, key=lambda item: (item.version, int(item)))
    )
    config["inbounds"][0]["route_exclude_address"] = excluded_addresses
    return config


def main(args):
    if len(args) != 5:
        raise SystemExit("usage: asako-hk.py PROFILE_JSON HYSTERIA2_JSON CERTIFICATE_PEM OUTPUT_JSON ANDROID_PROFILES_PY")
    profile, settings, certificate, output_path, android_profiles = args
    config = render(profile, settings, certificate, android_profiles)
    output_dir = os.path.dirname(output_path) or "."
    fd, temporary = tempfile.mkstemp(dir=output_dir, prefix=".asako-hk.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            json.dump(config, output, indent=2)
            output.write("\n")
        os.chmod(temporary, 0o600)
        os.replace(temporary, output_path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


if __name__ == "__main__":
    main(sys.argv[1:])
