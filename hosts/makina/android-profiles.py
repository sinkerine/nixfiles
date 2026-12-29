#!/usr/bin/env python3
"""Export local sing-box Android profiles without storing client secrets in Nix."""

import json
import os
import sys
import tempfile
from pathlib import Path


# Nix embeds this same registry in the installed export command. Source-tree
# invocation resolves it relative to this script.
SNI_TARGETS_FILE = Path(os.environ.get(
    "REALITY_SNI_TARGETS_FILE",
    Path(__file__).resolve().parents[1] / "common" / "reality-sni-targets.json",
))
with SNI_TARGETS_FILE.open(encoding="utf-8") as source:
    SNI_TARGETS = json.load(source)

PRIMARY_TARGETS_FILE = Path(os.environ.get(
    "REALITY_PRIMARY_TARGETS_FILE",
    Path(__file__).resolve().parents[1] / "common" / "reality-primary-targets.json",
))
with PRIMARY_TARGETS_FILE.open(encoding="utf-8") as source:
    PRIMARY_TARGETS = json.load(source)


SERVERS = {
    "amane": {
        "host": "167.148.6.201",
        "normal_port": 10087,
        "normal_key": "IM4pgDQbcql0ZIrzUWeU0HKE8GWbqsAV1t3c-PC20ks",
        "normal_short_id": "a1b2c3d4",
        "sni_key": "IM4pgDQbcql0ZIrzUWeU0HKE8GWbqsAV1t3c-PC20ks",
        "sni_short_id": "8c614ced",
    },
    "sachi": {
        "host": "mado.moe",
        "lan_host": "192.168.88.30",
        "normal_port": 10087,
        "normal_key": "-6pvY7DzL_M7q-7fNeZZrnxosjIFyNPltVCo4rFu1yo",
        "normal_short_id": "e5f60718",
        "sni_key": "-6pvY7DzL_M7q-7fNeZZrnxosjIFyNPltVCo4rFu1yo",
        "sni_short_id": "27323628",
    },
}
MICHIRU_PROXY_HOST = "103.117.101.12"
MICHIRU_PROXY_HOST_V6 = "2403:18c0:4:3cb:be24:11ff:fe2e:3260"
# Michiru's legacy REALITY listener; some hotel Wi-Fi rewrites TLS on 443.
MICHIRU_PROXY_PORT = 10087

HYSTERIA2_CERTIFICATE_FILE = Path(os.environ.get(
    "MICHIRU_HYSTERIA2_CERTIFICATE_FILE",
    Path(__file__).resolve().parents[1] / "modules/services/networking/regional-proxy/hysteria2-cert.pem",
))

LAN_DIRECT_CIDRS = [
    "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16",
    "172.16.0.0/12", "192.168.0.0/16", "fc00::/7", "fe80::/10",
]


def profile(uuid, server_name, mode, tailnet=False, tailnet_auth_key=None):
    server = SERVERS[server_name]
    spoofed = mode != "normal"
    sni = SNI_TARGETS[mode]["domain"] if spoofed else PRIMARY_TARGETS[server_name]
    # SNI profiles must carry control-plane and peer traffic through the same
    # allowed TLS connection, including when Sachi is the proxy server.
    tailnet_detour = "proxy" if spoofed or server_name != "sachi" else "direct"
    tailnet_outbound = "proxy" if spoofed else "tailscale"
    rules = [{"protocol": "dns", "action": "hijack-dns"}]
    if tailnet:
        rules.extend([
            {"action": "sniff"},
            {"domain": ["headscale.mado.moe"], "action": "route", "outbound": tailnet_detour},
            # SNI networks block direct DERP and UDP, which bypass the detour in
            # sing-box's Tailscale, so reach tailnet hosts via the proxy server.
            # Docker subnets are not routed; containers are reached via Traefik.
            {"ip_cidr": ["100.64.0.0/10", "fd7a:115c:a1e0::/48"], "action": "route", "outbound": tailnet_outbound},
        ])
    rules.extend([
        {"ip_cidr": LAN_DIRECT_CIDRS, "action": "route", "outbound": "direct"},
        {"ip_is_private": True, "action": "route", "outbound": "direct"},
    ])
    rule_sets = []
    if not spoofed:
        rules.extend([
            {"rule_set": ["geosite-cn"], "action": "route", "outbound": "direct"},
            {"rule_set": ["geoip-cn"], "action": "route", "outbound": "direct"},
        ])
        rule_sets = [
            {"tag": "geosite-cn", "type": "remote", "format": "binary", "url": "https://github.com/SagerNet/sing-geosite/raw/rule-set/geosite-cn.srs", "http_client": "rule-set-via-proxy"},
            {"tag": "geoip-cn", "type": "remote", "format": "binary", "url": "https://github.com/SagerNet/sing-geoip/raw/rule-set/geoip-cn.srs", "http_client": "rule-set-via-proxy"},
        ]
    tag = "proxy"
    outbound = {
        "type": "vless",
        "tag": tag,
        "server": server["host"],
        "server_port": 443 if spoofed else server["normal_port"],
        "uuid": uuid,
        "flow": "xtls-rprx-vision",
        "tls": {
            "enabled": True,
            "server_name": sni,
            "utls": {"enabled": True, "fingerprint": "chrome"},
            "reality": {
                "enabled": True,
                "public_key": server["sni_key"] if spoofed else server["normal_key"],
                "short_id": server["sni_short_id"] if spoofed else server["normal_short_id"],
            },
        },
    }
    if server_name == "sachi":
        public_outbound = {**outbound, "tag": "sachi-public"}
        lan_outbound = {**outbound, "tag": "sachi-lan", "server": server["lan_host"]}
        proxy_outbounds = [
            lan_outbound,
            public_outbound,
            {
                "type": "urltest",
                "tag": tag,
                "outbounds": ["sachi-lan", "sachi-public"],
                "interval": "10s",
            },
        ]
    else:
        proxy_outbounds = [outbound]
    result = {
        "log": {"level": "warn"},
        "dns": {
            "servers": [
                {"type": "udp", "tag": "bootstrap", "server": "9.9.9.9", "detour": "direct"},
                {"type": "https", "tag": "remote-dns", "server": "1.1.1.1", "path": "/dns-query", "detour": "proxy"},
            ],
            "final": "remote-dns",
        },
        # Keep TUN addresses inside the VPN route. SFA protects outbound sockets;
        # the LAN CIDR rule above sends local destinations through direct.
        "inbounds": [
            {
                "type": "tun",
                "tag": "tun-in",
                "address": ["198.18.0.1/30", "fdfe:dcba:9876::1/126"],
                "mtu": 9000,
                "auto_route": True,
                "strict_route": True,
            }
        ],
        "outbounds": proxy_outbounds + [{"type": "direct", "tag": "direct", "connect_timeout": "5s"}],
        "http_clients": [{"tag": "rule-set-via-proxy", "detour": "proxy"}],
        "route": {
            "final": "proxy",
            "auto_detect_interface": True,
            "default_domain_resolver": "bootstrap",
            "rules": rules,
            "rule_set": rule_sets,
        },
    }
    if tailnet:
        result["dns"]["reverse_mapping"] = True
        control_resolver = "remote-dns"
        if spoofed:
            if server_name == "sachi":
                # From Sachi, its public address reaches the router's TLS
                # service. Dial Headscale's LAN address through the SNI proxy
                # while retaining headscale.mado.moe for TLS verification.
                control_resolver = "control-dns"
                result["dns"]["servers"].insert(0, {
                    "type": "hosts", "tag": control_resolver,
                    "predefined": {"headscale.mado.moe": [server["lan_host"]]},
                })
            result["dns"]["rules"] = [{"domain": ["headscale.mado.moe"], "server": control_resolver}]
        elif server_name == "sachi":
            # Sachi's LAN DNS returns its private address. Resolving through
            # the proxy returns the public address and reaches the router's
            # TLS service instead of Headscale on this LAN.
            result["dns"]["servers"].insert(0, {"type": "local", "tag": "lan-dns"})
            result["dns"]["rules"] = [{"domain": ["headscale.mado.moe"], "server": "lan-dns"}]
        endpoint = {
            "type": "tailscale",
            "tag": "tailscale",
            # Keep independent Headscale identities for the Amane and Sachi
            # profiles. Variants for the same server share registration state.
            "state_directory": f"tailscale-{server_name}",
            "hostname": f"makina-{server_name}",
            "control_url": "https://headscale.mado.moe",
            "detour": tailnet_detour,
            "accept_routes": True,
            "exit_node": "sachi",
            "exit_node_allow_lan_access": True,
        }
        # Spoofed profiles leave the endpoint resolver unset so DNS rules apply:
        # Headscale uses control_resolver while DERP hostnames use the default
        # dual-stack resolver.
        if not spoofed and server_name == "sachi":
            endpoint["domain_resolver"] = "lan-dns"
        if tailnet_auth_key:
            endpoint["auth_key"] = tailnet_auth_key
        result["endpoints"] = [endpoint]
    return result


def michiru_hysteria2(tag, server, settings, certificate):
    """Obfuscated Hysteria2 outbound to Michiru; the tag prefix picks the exit."""
    return {
        "type": "hysteria2", "tag": tag, "server": server, "server_port": settings["port"],
        "password": settings["direct_password" if tag.startswith("hk-direct") else "us_password"],
        "obfs": {"type": "salamander", "password": settings["obfs_password"]},
        "tls": {"enabled": True, "server_name": "michiru-hy2", "alpn": ["h3"],
                "certificate": certificate.splitlines()},
    }


def hk_profile(config, tailnet_auth_key=None, *, always_proxy=False, hysteria2=None):
    required = ("host", "port", "direct_uuid", "us_uuid", "public_key", "short_id")
    missing = [key for key in required if key not in config]
    if missing:
        raise ValueError("HK profile config missing: " + ", ".join(missing))
    # Keep proxy credentials and TLS parameters in the encrypted config while
    # pinning Michiru's public relay address and relay port for Makina and Asako.
    host, port = MICHIRU_PROXY_HOST, MICHIRU_PROXY_PORT

    def vless(tag, uuid, server=host, server_port=port):
        return {
            "type": "vless", "tag": tag, "server": server, "server_port": server_port,
            "uuid": uuid,
            # Michiru's 10087 listener multiplexes app connections over a few
            # padded TLS sessions; many parallel sessions to one IP triggered
            # hotel detect-then-block filtering. Vision is incompatible with mux.
            "multiplex": {"enabled": True, "protocol": "h2mux", "max_connections": 2,
                          "min_streams": 8, "padding": True},
            "tls": {"enabled": True, "server_name": config.get("server_name") or PRIMARY_TARGETS["michiru"],
                    "utls": {"enabled": True, "fingerprint": "chrome"},
                    "reality": {"enabled": True, "public_key": config["public_key"],
                                "short_id": config["short_id"]}},
        }

    rules = [
        {"protocol": "dns", "action": "hijack-dns"},
        {"domain_suffix": ["mado.moe"], "action": "route", "outbound": "hk-direct"},
        # Forward outbound tailnet traffic through Michiru's hk-direct outbound
        # (matching Asako), while keeping the embedded Tailscale endpoint active
        # for Makina's own tailnet identity.
        {"ip_cidr": ["100.64.0.0/10", "fd7a:115c:a1e0::/48"], "action": "route", "outbound": "hk-direct"},
        {"ip_is_private": True, "action": "route", "outbound": "direct"},
        {"rule_set": ["geosite-google"], "action": "route", "outbound": "hk-us"},
        {"rule_set": ["geosite-cn"], "action": "route", "outbound": "direct"},
        {"rule_set": ["geoip-cn"], "action": "route", "outbound": "direct"},
        {"rule_set": ["geoip-us"], "action": "route", "outbound": "hk-us"},
    ]
    manual_us_domains = config.get("us_domains", [])
    if manual_us_domains:
        # Domain matches must win before destination-IP GeoIP rules.
        rules.insert(6, {"domain": manual_us_domains, "action": "route", "outbound": "hk-us"})
    sets = []
    for tag, url in (
        ("geosite-google", "https://github.com/SagerNet/sing-geosite/raw/rule-set/geosite-google.srs"),
        ("geosite-cn", "https://github.com/SagerNet/sing-geosite/raw/rule-set/geosite-cn.srs"),
        ("geoip-cn", "https://github.com/SagerNet/sing-geoip/raw/rule-set/geoip-cn.srs"),
        ("geoip-us", "https://github.com/SagerNet/sing-geoip/raw/rule-set/geoip-us.srs"),
    ):
        sets.append({"tag": tag, "type": "remote", "format": "binary", "url": url,
                     "http_client": "rule-set-via-hk-direct"})
    endpoint = {
        "type": "tailscale",
        "tag": "tailscale",
        # Reuse Makina's existing Sachi tailnet identity across these mutually
        # exclusive SFA profiles, avoiding a new Headscale credential/device.
        "state_directory": "tailscale-sachi",
        "hostname": "makina-sachi",
        "control_url": "https://headscale.mado.moe",
        "detour": "hk-direct",
        "domain_resolver": "managed-dns",
        "accept_routes": True,
        "exit_node": "sachi",
        "exit_node_allow_lan_access": True,
    }
    if tailnet_auth_key:
        endpoint["auth_key"] = tailnet_auth_key
    result = {
        "log": {"level": "warn"},
        "dns": {"servers": [
            {"type": "local", "tag": "local-dns"},
            {"type": "udp", "tag": "bootstrap", "server": "9.9.9.9", "detour": "direct"},
            {"type": "https", "tag": "managed-dns", "server": "1.1.1.1", "path": "/dns-query", "detour": "hk-direct"},
        ], "rules": [
            {"domain_suffix": ["mado.moe"], "server": "managed-dns"},
            {"rule_set": ["geosite-google"], "server": "managed-dns"},
            {"rule_set": ["geosite-cn"], "server": "local-dns"},
        ], "final": "managed-dns", "strategy": "ipv4_only", "reverse_mapping": True},
        "inbounds": [{"type": "tun", "tag": "tun-in",
                       "address": ["198.18.0.1/30", "fdfe:dcba:9876::1/126"],
                       "route_address": ["0.0.0.0/0", "fd7a:115c:a1e0::/48"],
                       "mtu": 9000, "auto_route": True, "strict_route": True}],
        "endpoints": [endpoint],
        "outbounds": [vless("hk-direct-v6", config["direct_uuid"], server=MICHIRU_PROXY_HOST_V6),
                      vless("hk-direct-v4", config["direct_uuid"], server=host),
                      {"type": "urltest", "tag": "hk-direct",
                       "outbounds": ["hk-direct-v4", "hk-direct-v6"],
                       "url": "https://www.gstatic.com/generate_204",
                       # Prefer IPv4: mobile IPv6 paths to Michiru can stall
                       # TCP dials; use IPv6 only after IPv4 fails its test.
                       "interval": "30s", "tolerance": 5000},
                      vless("hk-us-v6", config["us_uuid"], server=MICHIRU_PROXY_HOST_V6),
                      vless("hk-us-v4", config["us_uuid"], server=host),
                      {"type": "urltest", "tag": "hk-us",
                       "outbounds": ["hk-us-v4", "hk-us-v6"],
                       "url": "https://www.gstatic.com/generate_204",
                       "interval": "30s", "tolerance": 5000},
                      # SFA 1.14.2 rejects detours to a direct outbound without
                      # an explicit timeout (for example managed DNS bootstrap).
                      {"type": "direct", "tag": "direct", "connect_timeout": "5s"}],
        "http_clients": [{"tag": "rule-set-via-hk-direct", "detour": "hk-direct"}],
        "route": {"final": "hk-direct", "auto_detect_interface": True,
                  "default_domain_resolver": "bootstrap", "rules": rules, "rule_set": sets},
    }
    if hysteria2:
        # No REALITY fallback: urltest probes every member, and one REALITY
        # handshake makes hotel filters block Michiru's IP for Hysteria2 too.
        certificate = HYSTERIA2_CERTIFICATE_FILE.read_text(encoding="ascii")
        result["outbounds"] = [
            michiru_hysteria2(item["tag"], host, hysteria2, certificate)
            if item["type"] == "urltest" else item
            for item in result["outbounds"] if item["type"] != "vless"
        ]
    if always_proxy:
        # Keep LAN and tailnet access, but never bypass Michiru for China.
        china_sets = {"geosite-cn", "geoip-cn"}
        result["route"]["rules"] = [
            rule for rule in rules if not china_sets.intersection(rule.get("rule_set", []))
        ]
        result["route"]["rule_set"] = [item for item in sets if item["tag"] not in china_sets]
        result["dns"]["servers"] = [server for server in result["dns"]["servers"]
                                    if server["tag"] == "managed-dns"]
        result["dns"]["rules"] = []
        result["route"]["default_domain_resolver"] = "managed-dns"
    return result


def generate(secret_path, output_dir, tailnet_auth_keys=None):
    with open(secret_path, encoding="ascii") as secret:
        uuid = secret.read().strip()
    if not uuid:
        raise ValueError("SOPS client UUID file is empty")

    hk_config_path = os.environ.get("MICHIRU_PROFILE_CONFIG_FILE")
    if not hk_config_path:
        raise ValueError("MICHIRU_PROFILE_CONFIG_FILE is required")
    with open(hk_config_path, encoding="utf-8") as source:
        hk_source = json.load(source)
    hysteria2_path = os.environ.get("MICHIRU_HYSTERIA2_CONFIG_FILE")
    if not hysteria2_path:
        raise ValueError("MICHIRU_HYSTERIA2_CONFIG_FILE is required")
    with open(hysteria2_path, encoding="utf-8") as source:
        hysteria2 = json.load(source)

    os.makedirs(output_dir, mode=0o700, exist_ok=True)
    paths = []
    keys = tailnet_auth_keys or {}
    for server_name in SERVERS:
        for mode in ("normal", *SNI_TARGETS):
            suffix = "" if mode == "normal" else f"-{mode}"
            name = f"{server_name}{suffix}-tailscale"
            path = os.path.join(output_dir, f"{name}.json")
            fd, temporary = tempfile.mkstemp(dir=output_dir, prefix=f".{name}.", suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as output:
                    json.dump(profile(uuid, server_name, mode, True,
                                      keys.get(name) or keys.get(f"{server_name}-tailscale")), output, indent=2)
                    output.write("\n")
                os.replace(temporary, path)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
            paths.append(path)
    for name, always_proxy, settings in (
        ("michiru-cn-direct-tailscale", False, None),
        ("michiru-always-proxy-tailscale", True, None),
        ("michiru-cn-direct-hysteria2-tailscale", False, hysteria2),
        ("michiru-always-proxy-hysteria2-tailscale", True, hysteria2),
    ):
        hk_config = hk_profile(hk_source, keys.get(name) or keys.get("michiru-cn-direct-tailscale")
                               or keys.get("sachi-tailscale"), always_proxy=always_proxy,
                               hysteria2=settings)
        path = os.path.join(output_dir, f"{name}.json")
        fd, temporary = tempfile.mkstemp(dir=output_dir, prefix=f".{name}.", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as output:
                json.dump(hk_config, output, indent=2)
                output.write("\n")
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        paths.append(path)

    # Remove only the exact legacy profile files this generator used to emit.
    obsolete = {
        filename
        for server in SERVERS
        for filename in (
            f"{server}-normal.json",
            f"{server}-normal-tailscale.json",
            f"{server}-paypal.json",
        )
    } | {"michiru-cn.json"}
    for name in obsolete:
        try:
            os.unlink(os.path.join(output_dir, name))
        except FileNotFoundError:
            pass
    return paths


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit("usage: android-profiles.py SOPS_UUID_FILE OUTPUT_DIRECTORY [HEADSCALE_AUTH_KEYS_JSON]")
    auth_keys = None
    if len(sys.argv) == 4:
        with open(sys.argv[3], encoding="ascii") as source:
            auth_keys = json.load(source)
    for path in generate(sys.argv[1], sys.argv[2], auth_keys):
        print(path)
