{ config, lib, pkgs, ... }:

let
  cfg = config.my.services.regionalProxy;
  tunDnsUp = pkgs.writeShellScript "sing-box-hk-tun-dns-up" ''
    set -euo pipefail
    for _ in $(${pkgs.coreutils}/bin/seq 1 150); do
      if ${pkgs.iproute2}/bin/ip link show dev singtun-hk0 >/dev/null 2>&1; then
        printf 'nameserver 198.18.0.2\n' | ${pkgs.openresolv}/bin/resolvconf -x -a singtun-hk0
        exit 0
      fi
      if [ -n "''${MAINPID:-}" ] && ! kill -0 "$MAINPID" 2>/dev/null; then
        exit 0
      fi
      ${pkgs.coreutils}/bin/sleep 0.2
    done
    exit 1
  '';
in
{
  systemd.services.sing-box-hk-tun = lib.mkIf cfg.cnClient {
    description = "Asako Hong Kong sing-box TUN routing";
    after = [ "network-online.target" ];
    wants = [ "network-online.target" ];
    # Rule-set downloads can fail before Wi-Fi is up on boot. Keep retrying
    # instead of hitting systemd's start limit before connectivity returns.
    startLimitIntervalSec = 0;
    serviceConfig = {
      Type = "simple";
      RuntimeDirectory = "asako-hk";
      RuntimeDirectoryMode = "0700";
      # Holds the rule-set cache, so a start does not depend on downloads.
      StateDirectory = "asako-hk";
      StateDirectoryMode = "0700";
      Environment = [
        "REALITY_SNI_TARGETS_FILE=${../../../../common/reality-sni-targets.json}"
        "REALITY_PRIMARY_TARGETS_FILE=${../../../../common/reality-primary-targets.json}"
      ];
      ExecStartPre = "${pkgs.python3}/bin/python ${./asako-hk.py} ${config.sops.templates."asako-hk.json".path} ${config.sops.templates."asako-hysteria2.json".path} ${./hysteria2-cert.pem} /run/asako-hk/config.json ${../../../../makina/android-profiles.py}";
      ExecStart = "${pkgs.sing-box}/bin/sing-box run -c /run/asako-hk/config.json";
      ExecStartPost = "+${tunDnsUp}";
      ExecStopPost = "+-${pkgs.openresolv}/bin/resolvconf -f -d singtun-hk0";
      Restart = "on-failure";
      RestartSec = "3s";
      User = "root";
      CapabilityBoundingSet = "CAP_NET_ADMIN CAP_NET_BIND_SERVICE";
      AmbientCapabilities = "CAP_NET_ADMIN CAP_NET_BIND_SERVICE";
      NoNewPrivileges = true;
    };
  };
}
