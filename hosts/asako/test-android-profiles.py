import importlib.util
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path


spec = importlib.util.spec_from_file_location("android_profiles", Path(__file__).parents[1] / "makina" / "android-profiles.py")
android_profiles = importlib.util.module_from_spec(spec)
spec.loader.exec_module(android_profiles)
HYSTERIA2 = {"port": 49300, "direct_password": "direct-pw", "us_password": "us-pw", "obfs_password": "obfs-pw"}
state_path = Path(__file__).with_name("proxy-state.py")


class AndroidProfileTests(unittest.TestCase):
    def test_optional_makina_hk_profile_and_route_precedence(self):
        profile_config = {
            "host": "hk.example.net", "port": 10087,
            "direct_uuid": "11111111-1111-4111-8111-111111111111",
            "us_uuid": "22222222-2222-4222-8222-222222222222",
            "public_key": "public-key", "short_id": "abcd1234",
            "us_domains": ["example.com", "example.org"],
        }
        uuid = "00000000-0000-4000-8000-000000000000"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            secret = root / "uuid"
            secret.write_text(uuid, encoding="ascii")
            config_path = root / "hk.json"
            config_path.write_text(json.dumps(profile_config), encoding="utf-8")
            hysteria2_path = root / "hysteria2.json"
            hysteria2_path.write_text(json.dumps(HYSTERIA2), encoding="utf-8")
            hysteria2_env = patch.dict(os.environ, {"MICHIRU_HYSTERIA2_CONFIG_FILE": str(hysteria2_path)})
            hysteria2_env.start()
            self.addCleanup(hysteria2_env.stop)
            output = root / "profiles"
            old = os.environ.get("MICHIRU_PROFILE_CONFIG_FILE")
            os.environ["MICHIRU_PROFILE_CONFIG_FILE"] = str(config_path)
            try:
                paths = android_profiles.generate(secret, output)
            finally:
                if old is None:
                    os.environ.pop("MICHIRU_PROFILE_CONFIG_FILE", None)
                else:
                    os.environ["MICHIRU_PROFILE_CONFIG_FILE"] = old
            self.assertEqual(len(paths), 4 + len(android_profiles.SERVERS) * (1 + len(android_profiles.SNI_TARGETS)))
            config = json.loads((output / "michiru-cn-direct-tailscale.json").read_text())
            self.assertEqual(config["dns"]["strategy"], "ipv4_only")
            self.assertEqual(config["dns"]["final"], "managed-dns")
            dns_servers = {server["tag"]: server for server in config["dns"]["servers"]}
            self.assertEqual(dns_servers["managed-dns"]["detour"], "hk-direct")
            self.assertEqual(dns_servers["local-dns"]["type"], "local")
            self.assertEqual(config["dns"]["rules"], [
                {"domain_suffix": ["mado.moe"], "server": "managed-dns"},
                {"rule_set": ["geosite-google"], "server": "managed-dns"},
                {"rule_set": ["geosite-cn"], "server": "local-dns"},
            ])
            self.assertEqual(config["inbounds"][0]["address"], ["198.18.0.1/30", "fdfe:dcba:9876::1/126"])
            self.assertEqual(config["inbounds"][0]["route_address"], ["0.0.0.0/0", "fd7a:115c:a1e0::/48"])
            self.assertEqual(config["endpoints"], [{
                "type": "tailscale", "tag": "tailscale", "state_directory": "tailscale-sachi",
                "hostname": "makina-sachi", "control_url": "https://headscale.mado.moe",
                "detour": "hk-direct", "domain_resolver": "managed-dns", "accept_routes": True,
                "exit_node": "sachi", "exit_node_allow_lan_access": True,
            }])
            outbounds = {x["tag"]: x for x in config["outbounds"]}
            self.assertEqual(outbounds["hk-direct"]["type"], "urltest")
            self.assertEqual(outbounds["hk-direct"]["outbounds"], ["hk-direct-v4", "hk-direct-v6"])
            self.assertEqual(outbounds["hk-us"]["type"], "urltest")
            self.assertEqual(outbounds["hk-us"]["outbounds"], ["hk-us-v4", "hk-us-v6"])
            self.assertEqual([(outbounds[t]["server"], outbounds[t]["server_port"], outbounds[t]["uuid"]) for t in ("hk-direct-v6", "hk-direct-v4", "hk-us-v6", "hk-us-v4")], [
                (android_profiles.MICHIRU_PROXY_HOST_V6, android_profiles.MICHIRU_PROXY_PORT, profile_config["direct_uuid"]),
                ("103.117.101.12", android_profiles.MICHIRU_PROXY_PORT, profile_config["direct_uuid"]),
                (android_profiles.MICHIRU_PROXY_HOST_V6, android_profiles.MICHIRU_PROXY_PORT, profile_config["us_uuid"]),
                ("103.117.101.12", android_profiles.MICHIRU_PROXY_PORT, profile_config["us_uuid"]),
            ])
            self.assertEqual(outbounds["direct"], {
                "type": "direct", "tag": "direct", "connect_timeout": "5s",
            })
            rules = config["route"]["rules"]
            self.assertEqual(rules[1], {"domain_suffix": ["mado.moe"], "action": "route", "outbound": "hk-direct"})
            self.assertEqual(rules[2], {"ip_cidr": ["100.64.0.0/10", "fd7a:115c:a1e0::/48"], "action": "route", "outbound": "hk-direct"})
            self.assertEqual(rules[4], {"rule_set": ["geosite-google"], "action": "route", "outbound": "hk-us"})
            self.assertEqual(rules[5]["rule_set"], ["geosite-cn"])
            self.assertEqual(rules[6], {"domain": profile_config["us_domains"], "action": "route", "outbound": "hk-us"})
            self.assertEqual(rules[7]["rule_set"], ["geoip-cn"])
            self.assertEqual(rules[8], {"rule_set": ["geoip-us"], "action": "route", "outbound": "hk-us"})
            self.assertEqual(config["route"]["final"], "hk-direct")
            self.assertTrue(all(item["http_client"] == "rule-set-via-hk-direct" for item in config["route"]["rule_set"]))
            always = json.loads((output / "michiru-always-proxy-tailscale.json").read_text())
            self.assertEqual(always["endpoints"], config["endpoints"])
            self.assertEqual(always["route"]["final"], "hk-direct")
            self.assertEqual(always["route"]["default_domain_resolver"], "managed-dns")
            self.assertEqual(always["dns"]["servers"], [dns_servers["managed-dns"]])
            self.assertEqual(always["dns"]["rules"], [])
            self.assertEqual(always["route"]["rules"], [
                rule for rule in rules if rule.get("rule_set") not in (["geosite-cn"], ["geoip-cn"])
            ])
            self.assertEqual([item["tag"] for item in always["route"]["rule_set"]], ["geosite-google", "geoip-us"])
            for name, plain in (("cn-direct", config), ("always-proxy", always)):
                with self.subTest(hysteria2=name):
                    fast = json.loads((output / f"michiru-{name}-hysteria2-tailscale.json").read_text())
                    fast_outbounds = {x["tag"]: x for x in fast["outbounds"]}
                    # A REALITY handshake to Michiru gets its IP blocked on hotel Wi-Fi.
                    self.assertEqual(set(fast_outbounds), {"hk-direct", "hk-us", "direct"})
                    for tag, password in (("hk-direct", "direct-pw"), ("hk-us", "us-pw")):
                        hy2 = fast_outbounds[tag]
                        self.assertEqual((hy2["type"], hy2["server"], hy2["server_port"], hy2["password"]),
                                         ("hysteria2", "103.117.101.12", 49300, password))
                        self.assertEqual(hy2["obfs"], {"type": "salamander", "password": "obfs-pw"})
                    self.assertEqual({k: v for k, v in fast.items() if k != "outbounds"},
                                     {k: v for k, v in plain.items() if k != "outbounds"})
            enrolled = android_profiles.hk_profile(profile_config, "test-key", always_proxy=True)
            self.assertEqual(enrolled["endpoints"][0]["auth_key"], "test-key")

    def test_json_exports_preserve_routing_modes(self):
        uuid = "00000000-0000-4000-8000-000000000000"
        with tempfile.TemporaryDirectory() as temp:
            secret_path = Path(temp) / "uuid"
            secret_path.write_text(uuid, encoding="ascii")
            hk_config_path = Path(temp) / "hk.json"
            hk_config_path.write_text(json.dumps({
                "host": "hk.example.net", "port": 443,
                "direct_uuid": "11111111-1111-4111-8111-111111111111",
                "us_uuid": "22222222-2222-4222-8222-222222222222",
                "public_key": "public-key", "short_id": "abcd1234", "us_domains": [],
            }), encoding="utf-8")
            hysteria2_path = Path(temp) / "hysteria2.json"
            hysteria2_path.write_text(json.dumps(HYSTERIA2), encoding="utf-8")
            profile_env = patch.dict(os.environ, {
                "MICHIRU_PROFILE_CONFIG_FILE": str(hk_config_path),
                "MICHIRU_HYSTERIA2_CONFIG_FILE": str(hysteria2_path),
            })
            profile_env.start()
            self.addCleanup(profile_env.stop)
            output_dir = Path(temp) / "profiles"
            paths = [Path(path) for path in android_profiles.generate(secret_path, output_dir)]
            expected = {
                f"{server}{suffix}-tailscale.json"
                for server in android_profiles.SERVERS
                for suffix in ("", *(f"-{mode}" for mode in android_profiles.SNI_TARGETS))
            } | {"michiru-cn-direct-tailscale.json", "michiru-always-proxy-tailscale.json",
                 "michiru-cn-direct-hysteria2-tailscale.json", "michiru-always-proxy-hysteria2-tailscale.json"}
            self.assertEqual({path.name for path in paths}, expected)
            for path in paths:
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

            for server_name in android_profiles.SERVERS:
                for mode in ("normal", *android_profiles.SNI_TARGETS):
                        suffix = "" if mode == "normal" else f"-{mode}"
                        name = f"{server_name}{suffix}-tailscale"
                        config = json.loads((output_dir / f"{name}.json").read_text())
                        self.assertEqual(config["route"]["final"], "proxy")
                        self.assertNotIn("route_exclude_address", config["inbounds"][0])
                        self.assertIn(
                            {"ip_cidr": android_profiles.LAN_DIRECT_CIDRS, "action": "route", "outbound": "direct"},
                            config["route"]["rules"],
                        )
                        spoofed = mode != "normal"
                        tailnet_detour = "proxy" if spoofed or server_name != "sachi" else "direct"
                        control_resolver = "control-dns" if server_name == "sachi" else "remote-dns"
                        self.assertEqual(config["endpoints"], [{
                                "type": "tailscale", "tag": "tailscale", "state_directory": f"tailscale-{server_name}",
                                "hostname": f"makina-{server_name}",
                                "control_url": "https://headscale.mado.moe", "detour": tailnet_detour, "accept_routes": True,
                                "exit_node": "sachi", "exit_node_allow_lan_access": True,
                                **({} if spoofed else
                                   {"domain_resolver": "lan-dns"} if server_name == "sachi" else {}),
                            }])
                        self.assertEqual(config["route"]["rules"][1:4], [
                                {"action": "sniff"},
                                {"domain": ["headscale.mado.moe"], "action": "route", "outbound": tailnet_detour},
                                {"ip_cidr": ["100.64.0.0/10", "fd7a:115c:a1e0::/48"], "action": "route", "outbound": "proxy" if spoofed else "tailscale"},
                        ])
                        self.assertNotIn("strategy", config["dns"])
                        if spoofed:
                            self.assertEqual(config["dns"]["rules"], [{"domain": ["headscale.mado.moe"], "server": control_resolver}])
                            if server_name == "sachi":
                                self.assertIn({"type": "hosts", "tag": "control-dns", "predefined": {
                                    "headscale.mado.moe": [android_profiles.SERVERS["sachi"]["lan_host"]],
                                }}, config["dns"]["servers"])
                            self.assertFalse(any(item["tag"] == "lan-dns" for item in config["dns"]["servers"]))
                        elif server_name == "sachi":
                            self.assertIn({"type": "local", "tag": "lan-dns"}, config["dns"]["servers"])
                            self.assertEqual(config["dns"]["rules"], [{"domain": ["headscale.mado.moe"], "server": "lan-dns"}])
                        self.assertTrue(config["dns"]["reverse_mapping"])
                        direct = next(item for item in config["outbounds"] if item["tag"] == "direct")
                        self.assertEqual(direct["connect_timeout"], "5s")
                        self.assertEqual(config["dns"]["final"], "remote-dns")
                        dns = {item["tag"]: item for item in config["dns"]["servers"]}
                        self.assertEqual(dns["remote-dns"]["detour"], "proxy")
                        self.assertEqual(config["route"]["default_domain_resolver"], "bootstrap")
                        server = android_profiles.SERVERS[server_name]
                        if server_name == "sachi":
                            outbound = next(item for item in config["outbounds"] if item["tag"] == "sachi-public")
                            local_outbound = next(item for item in config["outbounds"] if item["tag"] == "sachi-lan")
                            proxy = next(item for item in config["outbounds"] if item["tag"] == "proxy")
                            self.assertEqual(proxy["type"], "urltest")
                            self.assertEqual(proxy["outbounds"], ["sachi-lan", "sachi-public"])
                            self.assertEqual(local_outbound["server"], server["lan_host"])
                        else:
                            outbound = next(item for item in config["outbounds"] if item["tag"] == "proxy")
                        self.assertEqual(outbound["server"], server["host"])
                        self.assertEqual(outbound["uuid"], uuid)
                        if mode != "normal":
                            self.assertEqual(outbound["server_port"], 443)
                            self.assertEqual(outbound["tls"]["server_name"], android_profiles.SNI_TARGETS[mode]["domain"])
                            self.assertEqual(outbound["tls"]["reality"]["short_id"], server["sni_short_id"])
                            if server_name == "sachi":
                                self.assertEqual(local_outbound["server_port"], 443)
                                self.assertEqual(local_outbound["tls"], outbound["tls"])
                            self.assertFalse(config["route"]["rule_set"])
                            self.assertFalse(any("cn" in json.dumps(rule).lower() for rule in config["route"]["rules"]))
                        else:
                            self.assertEqual(outbound["server_port"], server["normal_port"])
                            self.assertEqual(outbound["tls"]["server_name"], android_profiles.PRIMARY_TARGETS[server_name])
                            self.assertEqual(len(config["route"]["rule_set"]), 2)
                            self.assertTrue(all(item["http_client"] == "rule-set-via-proxy" for item in config["route"]["rule_set"]))
                            self.assertEqual(config["http_clients"], [{"tag": "rule-set-via-proxy", "detour": "proxy"}])

            keys = {
                "amane-tailscale": "amane-test-key",
                "michiru-cn-direct-tailscale": "sachi-test-key",
            }
            # A registry entry alone must produce a usable profile for every
            # server, including enrollment through the shared server identity.
            with patch.dict(android_profiles.SNI_TARGETS, {
                "new-airline": {"domain": "airline.example", "listen_port": 10123},
            }):
                android_profiles.generate(secret_path, output_dir, keys)
            for server_name in android_profiles.SERVERS:
                custom = json.loads((output_dir / f"{server_name}-new-airline-tailscale.json").read_text())
                outbound = next(item for item in custom["outbounds"] if item["type"] == "vless")
                self.assertEqual(outbound["server_port"], 443)
                self.assertEqual(outbound["tls"]["server_name"], "airline.example")
                self.assertEqual(custom["route"]["final"], "proxy")
                self.assertFalse(custom["route"]["rule_set"])
                self.assertEqual(custom["endpoints"][0]["state_directory"], f"tailscale-{server_name}")
                if server_name == "amane":
                    self.assertEqual(custom["endpoints"][0]["auth_key"], "amane-test-key")
            authorized = json.loads((output_dir / "amane-tailscale.json").read_text())
            self.assertEqual(authorized["endpoints"][0]["auth_key"], "amane-test-key")
            other = json.loads((output_dir / "sachi-tailscale.json").read_text())
            self.assertNotIn("auth_key", other["endpoints"][0])
            michiru = json.loads((output_dir / "michiru-cn-direct-tailscale.json").read_text())
            self.assertEqual(michiru["endpoints"][0]["auth_key"], "sachi-test-key")
            for outbound in michiru["outbounds"]:
                if outbound.get("type") == "vless":
                    self.assertEqual(outbound["tls"]["server_name"], android_profiles.PRIMARY_TARGETS["michiru"])
                    self.assertEqual(outbound["tls"]["server_name"], "www.apple.com")

    def test_primary_targets_env_override_for_store_safe_execution(self):
        with tempfile.TemporaryDirectory() as temp:
            override = Path(temp) / "primary.json"
            override.write_text(json.dumps({
                "amane": "amane.override.test",
                "sachi": "sachi.override.test",
                "michiru": "michiru.override.test",
            }))
            env = dict(os.environ, REALITY_PRIMARY_TARGETS_FILE=str(override))
            proc = subprocess.run(
                [
                    sys.executable, "-c",
                    "import importlib.util, json; "
                    f"spec = importlib.util.spec_from_file_location('ap', {str(Path(__file__).resolve().parents[1] / 'makina' / 'android-profiles.py')!r}); "
                    "mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); "
                    "p = mod.profile('u', 'amane', 'normal'); "
                    "hk = mod.hk_profile({'host': '1.2.3.4', 'port': 443, 'direct_uuid': 'd', 'us_uuid': 'u', 'public_key': 'k', 'short_id': 's'}); "
                    "print(json.dumps({'amane': p['outbounds'][0]['tls']['server_name'], 'michiru': hk['outbounds'][0]['tls']['server_name']}))",
                ],
                env=env, check=True, capture_output=True, text=True,
            )
            rendered = json.loads(proc.stdout)
            self.assertEqual(rendered["amane"], "amane.override.test")
            self.assertEqual(rendered["michiru"], "michiru.override.test")


class ProxyStateTests(unittest.TestCase):
    def setUp(self):
        # Never query or mutate the test host's real firewall. Model Tailscale's
        # IPv4 anti-spoof drop and its IPv6 chain, which has no matching drop.
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        firewall = Path(temporary.name) / "iptables"
        firewall.write_text(
            '#!/bin/sh\n'
            'if [ "$1" = "-S" ]; then\n'
            '  echo "-N ts-input"\n'
            '  echo "-A ts-input -i tailscale0 -j ACCEPT"\n'
            '  case "$0" in *ip6tables) ;; *) echo "-A ts-input -s 100.64.0.0/10 ! -i tailscale0 -j DROP" ;; esac\n'
            'fi\n'
        )
        firewall.chmod(0o755)
        firewall6 = firewall.with_name("ip6tables")
        firewall6.symlink_to(firewall)
        environment = patch.dict(os.environ, {
            "ASAKO_IPTABLES": str(firewall), "ASAKO_IP6TABLES": str(firewall6),
        })
        environment.start()
        self.addCleanup(environment.stop)

    def test_toggle_persists_and_boot_restore_honors_choice(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            state_dir = root / "state"
            calls = root / "systemctl.log"
            fake_systemctl = root / "systemctl"
            fake_systemctl.write_text("#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$CALL_LOG\"\n", encoding="utf-8")
            fake_systemctl.chmod(0o755)
            fake_ip = root / "ip"
            fake_ip.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            fake_ip.chmod(0o755)
            env = dict(os.environ, ASAKO_PROXY_STATE_DIR=str(state_dir), ASAKO_SYSTEMCTL=str(fake_systemctl), ASAKO_IP=str(fake_ip), CALL_LOG=str(calls))

            def run(*args):
                subprocess.run(["python3", str(state_path), *args], env=env, check=True)

            run("michiru")
            self.assertEqual((state_dir / "state").read_text().strip(), "michiru")
            self.assertEqual(calls.read_text().splitlines(), ["stop sing-box-tun.service", "start sing-box-hk-tun.service"])
            calls.unlink()
            # Existing installations saved the previous name; restore migrates it.
            (state_dir / "state").write_text("hk\n", encoding="ascii")
            run("restore", "off")
            self.assertEqual((state_dir / "state").read_text().strip(), "michiru")
            self.assertEqual(calls.read_text().splitlines(), ["stop sing-box-tun.service", "start sing-box-hk-tun.service"])

            calls.unlink()
            run("off")
            self.assertEqual((state_dir / "state").read_text().strip(), "off")
            self.assertEqual(calls.read_text().splitlines(), ["stop sing-box-hk-tun.service", "stop sing-box-tun.service"])
            calls.unlink()
            run("restore", "off")
            self.assertEqual(calls.read_text().splitlines(), ["stop sing-box-hk-tun.service", "stop sing-box-tun.service"])

    def test_hk_switch_keeps_guard_and_stops_other_tun(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            calls = root / "systemctl.log"
            fake_systemctl = root / "systemctl"
            fake_systemctl.write_text("#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$CALL_LOG\"\n", encoding="utf-8")
            fake_systemctl.chmod(0o755)
            ip_calls = root / "ip.log"
            fake_ip = root / "ip"
            fake_ip.write_text("#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$IP_LOG\"\n", encoding="utf-8")
            fake_ip.chmod(0o755)
            env = dict(os.environ, ASAKO_PROXY_STATE_DIR=str(root / "state"), ASAKO_SYSTEMCTL=str(fake_systemctl),
                       ASAKO_IP=str(fake_ip), CALL_LOG=str(calls), IP_LOG=str(ip_calls))
            subprocess.run(["python3", str(state_path), "michiru"], env=env, check=True)
            self.assertEqual(calls.read_text().splitlines(), ["stop sing-box-tun.service", "start sing-box-hk-tun.service"])
            self.assertEqual((root / "state" / "state").read_text().strip(), "michiru")
            routes = ip_calls.read_text()
            self.assertIn("route replace blackhole 100.64.0.0/10 table 110", routes)
            self.assertIn("rule add priority 999 iif lo from 100.64.0.0/10 to 100.64.0.0/10 lookup 52", routes)
            self.assertIn("rule add priority 999 iif lo from fd7a:115c:a1e0::/48 to fd7a:115c:a1e0::/48 lookup 52", routes)
            self.assertIn("rule add priority 1001 iif lo to 100.64.0.0/10 lookup 110", routes)
            self.assertIn("rule add priority 1000 iif lo to 100.64.0.0/10 lookup 109", routes)
            calls.unlink()
            ip_calls.unlink()
            subprocess.run(["python3", str(state_path), "off"], env=env, check=True)
            self.assertEqual(calls.read_text().splitlines(), ["stop sing-box-hk-tun.service", "stop sing-box-tun.service"])
            off_routes = ip_calls.read_text()
            self.assertIn("rule del priority 999 iif lo from 100.64.0.0/10 to 100.64.0.0/10 lookup 52", off_routes)
            self.assertIn("rule del priority 999 iif lo from fd7a:115c:a1e0::/48 to fd7a:115c:a1e0::/48 lookup 52", off_routes)
            self.assertIn("route del blackhole 100.64.0.0/10 table 110", off_routes)

    def test_failed_clash_switch_leaves_saved_hk_guard_installed(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            state_dir = root / "state"
            state_dir.mkdir()
            (state_dir / "state").write_text("hk\n", encoding="ascii")
            calls = root / "systemctl.log"
            fake_systemctl = root / "systemctl"
            fake_systemctl.write_text("#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$CALL_LOG\"\n", encoding="utf-8")
            fake_systemctl.chmod(0o755)
            ip_calls = root / "ip.log"
            fake_ip = root / "ip"
            fake_ip.write_text("#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$IP_LOG\"\n", encoding="utf-8")
            fake_ip.chmod(0o755)
            env = dict(os.environ, ASAKO_PROXY_STATE_DIR=str(state_dir), ASAKO_SYSTEMCTL=str(fake_systemctl),
                       ASAKO_IP=str(fake_ip), CALL_LOG=str(calls), IP_LOG=str(ip_calls),
                       ASAKO_CLASH_API="http://127.0.0.1:1", ASAKO_CLASH_ATTEMPTS="1",
                       ASAKO_CLASH_RETRY_DELAY="0")
            subprocess.run(["python3", str(state_path), "guard"], env=env, check=True)
            ip_calls.unlink()
            result = subprocess.run(["python3", str(state_path), "sachi"], env=env, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual((state_dir / "state").read_text().strip(), "hk")
            self.assertEqual(calls.read_text().splitlines(), ["stop sing-box-hk-tun.service", "start sing-box-tun.service"])
            self.assertFalse(ip_calls.exists())

    def test_boot_guard_installs_both_family_blackholes_and_precedes_tailscaled(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            state_dir = root / "state"
            state_dir.mkdir()
            (state_dir / "state").write_text("hk\n", encoding="ascii")
            ip_calls = root / "ip.log"
            fake_ip = root / "ip"
            fake_ip.write_text("#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$IP_LOG\"\n", encoding="utf-8")
            fake_ip.chmod(0o755)
            env = dict(os.environ, ASAKO_PROXY_STATE_DIR=str(state_dir), ASAKO_IP=str(fake_ip), IP_LOG=str(ip_calls))
            subprocess.run(["python3", str(state_path), "guard"], env=env, check=True)
            routes = ip_calls.read_text()
            self.assertIn("-4 route replace blackhole 100.64.0.0/10 table 110", routes)
            self.assertIn("-6 route replace blackhole fd7a:115c:a1e0::/48 table 110", routes)
            self.assertIn("-4 rule add priority 999 iif lo from 100.64.0.0/10 to 100.64.0.0/10 lookup 52", routes)
            self.assertIn("-6 rule add priority 999 iif lo from fd7a:115c:a1e0::/48 to fd7a:115c:a1e0::/48 lookup 52", routes)
            self.assertIn("-4 rule add priority 1001 iif lo to 100.64.0.0/10 lookup 110", routes)
            self.assertIn("-6 rule add priority 1001 iif lo to fd7a:115c:a1e0::/48 lookup 110", routes)
            self.assertNotIn("sing-box-hk-tun", routes)

        options = Path(__file__).with_name("proxy-options.nix").read_text(encoding="utf-8")
        guard = options.split("systemd.services.asako-proxy-hk-guard = {", 1)[1].split("};", 1)[0]
        self.assertIn('wantedBy = [ "tailscaled.service" ]', guard)
        self.assertIn('requiredBy = [ "tailscaled.service" ]', guard)
        self.assertIn('before = [ "tailscaled.service" ]', guard)
        restore = options.split("systemd.services.asako-proxy-restore = {", 1)[1].split("};", 1)[0]
        self.assertIn('"asako-proxy-hk-guard.service"', restore)

    def test_hk_restore_retries_until_tailscale_ts_input_ready(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            state_dir = root / "state"
            state_dir.mkdir()
            (state_dir / "state").write_text("michiru\n", encoding="ascii")
            calls = root / "systemctl.log"
            fake_systemctl = root / "systemctl"
            fake_systemctl.write_text("#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$CALL_LOG\"\n", encoding="utf-8")
            fake_systemctl.chmod(0o755)
            fake_ip = root / "ip"
            fake_ip.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            fake_ip.chmod(0o755)
            counter = root / "iptables.count"
            iptables_log = root / "iptables.log"
            fake_iptables = root / "iptables"
            fake_iptables.write_text(
                '#!/bin/sh\n'
                'if [ "$1" = "-S" ]; then\n'
                '  n=$(cat "$COUNT_FILE" 2>/dev/null || echo 0)\n'
                '  n=$((n + 1))\n'
                '  printf "%s" "$n" > "$COUNT_FILE"\n'
                '  if [ "$n" -lt 3 ]; then\n'
                '    exit 1\n'
                '  fi\n'
                '  echo "-N ts-input"\n'
                '  echo "-A ts-input -i tailscale0 -j ACCEPT"\n'
                '  case "$0" in *ip6tables) ;; *) echo "-A ts-input -s 100.64.0.0/10 ! -i tailscale0 -j DROP" ;; esac\n'
                '  exit 0\n'
                'fi\n'
                'printf "%s\\n" "$*" >> "$IPTABLES_LOG"\n',
                encoding="utf-8",
            )
            fake_iptables.chmod(0o755)
            fake_ip6tables = root / "ip6tables"
            fake_ip6tables.symlink_to(fake_iptables)
            env = dict(
                os.environ,
                ASAKO_PROXY_STATE_DIR=str(state_dir),
                ASAKO_SYSTEMCTL=str(fake_systemctl),
                ASAKO_IP=str(fake_ip),
                ASAKO_IPTABLES=str(fake_iptables),
                ASAKO_IP6TABLES=str(fake_ip6tables),
                ASAKO_TS_INPUT_ATTEMPTS="5",
                ASAKO_TS_INPUT_RETRY_DELAY="0",
                CALL_LOG=str(calls),
                COUNT_FILE=str(counter),
                IPTABLES_LOG=str(iptables_log),
            )
            subprocess.run(["python3", str(state_path), "restore", "off"], env=env, check=True)
            self.assertEqual(calls.read_text().splitlines(), ["stop sing-box-tun.service", "start sing-box-hk-tun.service"])
            self.assertIn("-I ts-input 2 -i singtun-hk0 -s 100.64.0.0/10 -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT", iptables_log.read_text())

            # Fails closed (stops HK TUN) if ts-input never appears.
            calls.unlink()
            counter.write_text("0", encoding="ascii")
            fail_env = dict(env, ASAKO_TS_INPUT_ATTEMPTS="2")
            result = subprocess.run(["python3", str(state_path), "restore", "off"], env=fail_env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("ts-input chain is unavailable", result.stderr)
            self.assertEqual(
                calls.read_text().splitlines(),
                ["stop sing-box-tun.service", "start sing-box-hk-tun.service", "stop sing-box-hk-tun.service"],
            )


if __name__ == "__main__":
    unittest.main()
