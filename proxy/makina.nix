# Exports Makina's sing-box Android profiles, decrypting secrets with the
# calling user's host age key.
{ coreutils, inetutils, python3, sops, writeShellApplication, writeText }:

let
  inherit (import ../hosts/modules/misc/ports.nix { lib = { }; mylib = { attrsOption = null; }; }) config;
in
writeShellApplication {
  name = "makina-sing-box-android-profiles";
  runtimeInputs = [ coreutils inetutils python3 sops ];
  text = ''
    umask 077
    out="''${1:-/nas/storage/inbox/singbox}"
    if [ "$out" = /nas/storage/inbox/singbox ] && [ ! -d /nas/storage/inbox ]; then
      echo "NAS inbox is unavailable: /nas/storage/inbox" >&2
      exit 1
    fi
    export SOPS_AGE_KEY_FILE="''${SOPS_AGE_KEY_FILE:-/keys/age/$(hostname).txt}"
    inputs="$(mktemp -d)"
    trap 'rm -rf "$inputs"' EXIT
    sops -d --output-type json ${../hosts/makina/secrets.yaml} > "$inputs/makina.json"
    sops -d --output-type json ${../hosts/michiru/relay-secrets.yaml} > "$inputs/relay.json"
    python3 ${writeText "makina-inputs.py" ''
      import json, sys
      from pathlib import Path
      root = Path(sys.argv[1])
      makina = json.loads((root / "makina.json").read_text())
      relay = json.loads((root / "relay.json").read_text())
      amane, sachi = (makina[f"makina{name}HeadscaleAuthKey"].strip() for name in ("Amane", "Sachi"))
      (root / "uuid").write_text(makina["makinaXrayClientId"])
      (root / "hk.json").write_text(relay["asakoHKProfile"])
      (root / "hysteria2.json").write_text(json.dumps({
          "port": ${toString config.my.ports.hysteria2.listen},
          "direct_password": relay["hy2DirectPassword"],
          "us_password": relay["hy2USPassword"],
          "obfs_password": relay["hy2ObfsPassword"],
      }))
      (root / "servers.json").write_text(json.dumps({
          "port": ${toString config.my.ports.hysteria2.listen},
          "password": makina["hy2MakinaPassword"],
          "obfs_password": makina["hy2ObfsPassword"],
      }))
      (root / "keys.json").write_text(json.dumps({
          "amane-tailscale": amane, "amane-paypal-tailscale": amane,
          "sachi-tailscale": sachi, "sachi-paypal-tailscale": sachi,
          "michiru-cn-direct-tailscale": sachi,
      }))
    ''} "$inputs"
    export MICHIRU_PROFILE_CONFIG_FILE="''${MICHIRU_PROFILE_CONFIG_FILE:-$inputs/hk.json}"
    export MICHIRU_HYSTERIA2_CONFIG_FILE="''${MICHIRU_HYSTERIA2_CONFIG_FILE:-$inputs/hysteria2.json}"
    export HYSTERIA2_CONFIG_FILE="''${HYSTERIA2_CONFIG_FILE:-$inputs/servers.json}"
    export HYSTERIA2_CERTIFICATE_FILE=${../hosts/common/hysteria2-cert.pem}
    export MICHIRU_HYSTERIA2_CERTIFICATE_FILE=${../hosts/modules/services/networking/regional-proxy/hysteria2-cert.pem}
    export REALITY_SNI_TARGETS_FILE=${../hosts/common/reality-sni-targets.json}
    python3 ${../hosts/makina/android-profiles.py} "$inputs/uuid" "$out" "$inputs/keys.json"
  '';
}
