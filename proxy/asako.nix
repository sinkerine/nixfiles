# Everything Asako's proxy units run: sing-box, configs, scripts and encrypted
# secrets. hosts/asako/proxy-options.nix holds only the units, which point at
# the profile this is installed into.
{ lib, coreutils, curl, formats, iproute2, iptables, linkFarm, openresolv, python3, sing-box, sing-geoip, sing-geosite, sops, systemd, writeShellScript }:

let
  inherit (import ../hosts/modules/misc/ports.nix { inherit lib; mylib = { }; }) config;
  ports = config.my.ports;
  regionalProxy = ../hosts/modules/services/networking/regional-proxy;
  primaryTargets = lib.importJSON ../hosts/common/reality-primary-targets.json;
  json = formats.json { };

  # prepare.py replaces "@name@" values with decrypted secrets at service start.
  vless = { tag, server, serverName, publicKey, shortId }: {
    type = "vless";
    inherit tag server;
    server_port = ports.xray.listen;
    uuid = "@xrayClientId@";
    flow = "xtls-rprx-vision";
    domain_resolver = "local-dns";
    tls = {
      enabled = true;
      server_name = serverName;
      utls = { enabled = true; fingerprint = "chrome"; };
      reality = { enabled = true; public_key = publicKey; short_id = shortId; };
    };
  };
  sachi = tag: server: vless {
    inherit tag server;
    serverName = primaryTargets.sachi;
    publicKey = "-6pvY7DzL_M7q-7fNeZZrnxosjIFyNPltVCo4rFu1yo";
    shortId = "e5f60718";
  };
  outbounds = [
    (vless {
      tag = "amane";
      server = "167.148.6.201";
      serverName = primaryTargets.amane;
      publicKey = "IM4pgDQbcql0ZIrzUWeU0HKE8GWbqsAV1t3c-PC20ks";
      shortId = "a1b2c3d4";
    })
    (sachi "sachi-local" "sachi.m.mado.moe")
    (sachi "sachi-public" "mado.moe")
    { type = "urltest"; tag = "sachi"; outbounds = [ "sachi-local" "sachi-public" ]; interval = "10s"; }
    { type = "selector"; tag = "proxy"; outbounds = [ "amane" "sachi" ]; default = "amane"; }
    { type = "direct"; tag = "direct"; connect_timeout = "5s"; }
  ];
  # Shipped with the bundle: a download at start would go through a relay that
  # may be unreachable, and sing-box exits when it fails.
  ruleSets = lib.genAttrs [ "geosite-cn" "geosite-google" "geoip-cn" "geoip-us" ] (tag: {
    inherit tag;
    type = "local";
    format = "binary";
    path = "${if lib.hasPrefix "geosite" tag then sing-geosite else sing-geoip}/share/sing-box/rule-set/${tag}.srs";
  });

  templates = {
    proxy = json.generate "sing-box-proxy.json" {
      log.level = "warn";
      dns.servers = [ { type = "local"; tag = "local-dns"; } ];
      inbounds = [
        { type = "socks"; tag = "socks-in"; listen = "127.0.0.1"; listen_port = 10809; }
        { type = "http"; tag = "http-in"; listen = "127.0.0.1"; listen_port = 10808; }
      ];
      inherit outbounds;
      route = {
        final = "proxy";
        auto_detect_interface = true;
        default_domain_resolver = "local-dns";
        rules = [
          { rule_set = [ "geosite-cn" ]; action = "route"; outbound = "direct"; }
          { rule_set = [ "geoip-cn" ]; action = "route"; outbound = "direct"; }
        ];
        rule_set = [ ruleSets.geosite-cn ruleSets.geoip-cn ];
      };
    };
    tun = json.generate "sing-box-tun.json" {
      log.level = "warn";
      experimental = {
        clash_api.external_controller = "127.0.0.1:19090";
        # Keeps the selected exit when the TUN restarts.
        cache_file = { enabled = true; path = "/var/lib/asako-proxy/tun-cache.db"; };
      };
      dns = {
        servers = [
          { type = "udp"; tag = "local-dns"; server = "223.5.5.5"; detour = "direct"; }
          { type = "https"; tag = "remote-dns"; server = "1.1.1.1"; path = "/dns-query"; detour = "proxy"; }
        ];
        final = "remote-dns";
      };
      inbounds = [ {
        type = "tun";
        tag = "tun-in";
        interface_name = "singtun0";
        address = [ "198.18.0.1/30" "fdfe:dcba:9876::1/126" ];
        mtu = 9000;
        auto_route = true;
        strict_route = true;
        route_exclude_address = [ "10.0.0.0/8" "100.64.0.0/10" "127.0.0.0/8" "169.254.0.0/16" "172.16.0.0/12" "192.168.0.0/16" "fd00::/8" "fe80::/10" ];
      } ];
      inherit outbounds;
      route = {
        final = "proxy";
        auto_detect_interface = true;
        default_domain_resolver = "local-dns";
        rules = [ { protocol = "dns"; action = "hijack-dns"; } ];
      };
    };
    rule-sets = json.generate "rule-sets.json" ruleSets;
    hysteria2 = json.generate "asako-hysteria2.json" {
      port = ports.hysteria2.listen;
      direct_password = "@hy2DirectPassword@";
      us_password = "@hy2USPassword@";
      obfs_password = "@hy2ObfsPassword@";
    };
  };

  python = "${python3}/bin/python";
in
linkFarm "asako-proxy" {
  sing-box = "${sing-box}/bin/sing-box";
  prepare = writeShellScript "asako-proxy-prepare" ''
    export SOPS=${sops}/bin/sops SOPS_AGE_KEY_FILE=/keys/age/asako.txt
    export PROXY_TEMPLATE=${templates.proxy} TUN_TEMPLATE=${templates.tun} HYSTERIA2_TEMPLATE=${templates.hysteria2}
    export RULE_SETS=${templates.rule-sets}
    export ASAKO_SECRETS=${../hosts/asako/secrets.yaml} RELAY_SECRETS=${../hosts/michiru/relay-secrets.yaml}
    export ASAKO_HK=${regionalProxy + "/asako-hk.py"} ANDROID_PROFILES=${../hosts/makina/android-profiles.py}
    export HYSTERIA2_CERTIFICATE=${regionalProxy + "/hysteria2-cert.pem"}
    export MICHIRU_HYSTERIA2_CERTIFICATE_FILE=$HYSTERIA2_CERTIFICATE
    export REALITY_SNI_TARGETS_FILE=${../hosts/common/reality-sni-targets.json}
    export REALITY_PRIMARY_TARGETS_FILE=${../hosts/common/reality-primary-targets.json}
    exec ${python} ${./prepare.py} "$@"
  '';
  # Point system DNS at the TUN once its interface exists.
  dns-up = writeShellScript "asako-proxy-dns-up" ''
    set -euo pipefail
    for _ in $(${coreutils}/bin/seq 1 150); do
      if ${iproute2}/bin/ip link show dev "$1" >/dev/null 2>&1; then
        printf 'nameserver 198.18.0.2\n' | ${openresolv}/bin/resolvconf -x -a "$1"
        exit 0
      fi
      if [ -n "''${MAINPID:-}" ] && ! kill -0 "$MAINPID" 2>/dev/null; then
        exit 0
      fi
      ${coreutils}/bin/sleep 0.2
    done
    exit 1
  '';
  dns-down = writeShellScript "asako-proxy-dns-down" ''
    exec ${openresolv}/bin/resolvconf -f -d "$1"
  '';
  state = writeShellScript "asako-proxy-state" ''
    export ASAKO_IP=${iproute2}/bin/ip
    export ASAKO_IPTABLES=${iptables}/bin/iptables ASAKO_IP6TABLES=${iptables}/bin/ip6tables
    export ASAKO_SYSTEMCTL=${systemd}/bin/systemctl
    exec ${python} ${../hosts/asako/proxy-state.py} "$@"
  '';
  watchdog = writeShellScript "asako-proxy-watchdog" ''
    export ASAKO_CURL=${curl}/bin/curl ASAKO_SYSTEMCTL=${systemd}/bin/systemctl
    exec ${python} ${../hosts/asako/hk-watchdog.py}
  '';
}
