#!/usr/bin/env python3
"""Decrypt Asako's proxy secrets and render one sing-box config."""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def secret(source, name):
    return subprocess.run(
        [os.environ["SOPS"], "-d", "--extract", json.dumps([name]), os.environ[source]],
        check=True, stdout=subprocess.PIPE, text=True,
    ).stdout.strip()


def fill(value, secrets):
    if isinstance(value, dict):
        return {key: fill(item, secrets) for key, item in value.items()}
    if isinstance(value, list):
        return [fill(item, secrets) for item in value]
    if isinstance(value, str) and value.startswith("@") and value.endswith("@"):
        return secrets[value[1:-1]]
    return value


def template(name, source, secret_names):
    content = json.loads(Path(os.environ[name]).read_text(encoding="utf-8"))
    return fill(content, {key: secret(source, key) for key in secret_names})


def michiru():
    spec = importlib.util.spec_from_file_location("asako_hk", os.environ["ASAKO_HK"])
    asako_hk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(asako_hk)
    with tempfile.TemporaryDirectory(dir="/run") as directory:
        profile, settings = Path(directory, "profile.json"), Path(directory, "hysteria2.json")
        profile.write_text(secret("RELAY_SECRETS", "asakoHKProfile"), encoding="utf-8")
        settings.write_text(json.dumps(template(
            "MICHIRU_TEMPLATE", "RELAY_SECRETS", ("hy2DirectPassword", "hy2USPassword", "hy2ObfsPassword"),
        )), encoding="utf-8")
        config = asako_hk.render(profile, settings, os.environ["ANDROID_PROFILES"])
    rule_sets = json.loads(Path(os.environ["RULE_SETS"]).read_text(encoding="utf-8"))
    config["route"]["rule_set"] = [rule_sets[item["tag"]] for item in config["route"]["rule_set"]]
    return config


RENDERERS = {
    "proxy": lambda: template("PROXY_TEMPLATE", "HYSTERIA2_SECRETS", ("hy2AsakoPassword", "hy2ObfsPassword")),
    "tun": lambda: template("TUN_TEMPLATE", "HYSTERIA2_SECRETS", ("hy2AsakoPassword", "hy2ObfsPassword")),
    "michiru": michiru,
}


def main(args):
    if len(args) != 2 or args[0] not in RENDERERS:
        raise SystemExit("usage: prepare.py proxy|tun|michiru OUTPUT_JSON")
    os.umask(0o077)
    output = Path(args[1])
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(RENDERERS[args[0]](), indent=2) + "\n", encoding="utf-8")
    temporary.replace(output)


if __name__ == "__main__":
    main(sys.argv[1:])
