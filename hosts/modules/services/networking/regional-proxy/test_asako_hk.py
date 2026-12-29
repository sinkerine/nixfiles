import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


spec = importlib.util.spec_from_file_location("asako_hk", Path(__file__).with_name("asako-hk.py"))
asako_hk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(asako_hk)


HYSTERIA2 = {"port": 49300, "direct_password": "direct-pw", "us_password": "us-pw", "obfs_password": "obfs-pw"}
CERTIFICATE = Path(__file__).with_name("hysteria2-cert.pem")


class AsakoHKConfigTests(unittest.TestCase):
    def test_runtime_profile_renders_hk_routes_without_store_secrets(self):
        profile = {
            "host": "203.0.113.2", "port": 10087,
            "direct_uuid": "11111111-1111-4111-8111-111111111111",
            "us_uuid": "22222222-2222-4222-8222-222222222222",
            "public_key": "key-from-runtime", "short_id": "abcd1234",
            "us_domains": ["example.com"],
        }
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "asako-hk.json"
            source.write_text(json.dumps(profile), encoding="utf-8")
            settings = Path(temp) / "hysteria2.json"
            settings.write_text(json.dumps(HYSTERIA2), encoding="utf-8")
            android_profiles = Path(__file__).parents[4] / "makina" / "android-profiles.py"
            config = asako_hk.render(source, settings, CERTIFICATE, android_profiles)
        self.assertEqual(config["inbounds"][0]["interface_name"], "singtun-hk0")
        self.assertEqual(config["inbounds"][0]["address"], ["198.18.0.1/30", "fdfe:dcba:9876::1/126"])
        self.assertEqual(config["inbounds"][0]["route_address"], ["0.0.0.0/0", "fd7a:115c:a1e0::/48"])
        self.assertNotIn("endpoints", config)
        outbounds = {x["tag"]: x for x in config["outbounds"]}
        self.assertEqual(outbounds["hk-direct"]["type"], "urltest")
        self.assertEqual(outbounds["hk-direct"]["outbounds"], ["hk-direct-v4", "hk-direct-v6"])
        self.assertEqual(outbounds["hk-us"]["type"], "urltest")
        self.assertEqual(outbounds["hk-us"]["outbounds"], ["hk-us-v4", "hk-us-v6"])
        for tag, server, password in (
            ("hk-direct-v4", "103.117.101.12", "direct-pw"),
            ("hk-direct-v6", "2403:18c0:4:3cb:be24:11ff:fe2e:3260", "direct-pw"),
            ("hk-us-v4", "103.117.101.12", "us-pw"),
            ("hk-us-v6", "2403:18c0:4:3cb:be24:11ff:fe2e:3260", "us-pw"),
        ):
            with self.subTest(tag=tag):
                outbound = outbounds[tag]
                self.assertEqual((outbound["type"], outbound["server"], outbound["server_port"]),
                                 ("hysteria2", server, 49300))
                self.assertEqual(outbound["password"], password)
                self.assertEqual(outbound["obfs"], {"type": "salamander", "password": "obfs-pw"})
                self.assertNotIn("insecure", outbound["tls"])
        self.assertTrue(config["experimental"]["cache_file"]["enabled"])
        rules = config["route"]["rules"]
        self.assertEqual(rules[0]["action"], "sniff")
        self.assertEqual(rules[2]["domain_suffix"], ["mado.moe"])
        self.assertEqual(rules[3]["ip_cidr"], ["100.64.0.0/10", "fd7a:115c:a1e0::/48"])
        self.assertEqual(rules[3]["outbound"], "hk-direct")
        self.assertEqual(rules[5]["rule_set"], ["geosite-google"])
        self.assertEqual(rules[5]["outbound"], "hk-us")
        self.assertEqual(rules[7]["domain"], ["example.com"])
        self.assertIn("203.0.113.2/32", config["inbounds"][0]["route_exclude_address"])
        self.assertIn("103.117.101.12/32", config["inbounds"][0]["route_exclude_address"])
        self.assertIn("2403:18c0:4:3cb:be24:11ff:fe2e:3260/128", config["inbounds"][0]["route_exclude_address"])
        self.assertEqual(config["dns"]["strategy"], "ipv4_only")
        dns_servers = {s["tag"]: s for s in config["dns"]["servers"]}
        self.assertEqual(
            dns_servers["local-dns"],
            {"type": "udp", "tag": "local-dns", "server": "223.5.5.5", "detour": "direct"},
        )
        self.assertEqual(config["dns"]["rules"][1], {"rule_set": ["geosite-google"], "server": "managed-dns"})
        self.assertEqual(config["dns"]["rules"][2]["server"], "local-dns")
        self.assertNotIn("vless", {o["type"] for o in config["outbounds"]})


if __name__ == "__main__":
    unittest.main()
