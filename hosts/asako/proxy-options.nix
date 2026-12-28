{ config, lib, pkgs, ... }:

let
  stateEnvironment = {
    ASAKO_IP = "${pkgs.iproute2}/bin/ip";
    ASAKO_IPTABLES = "${pkgs.iptables}/bin/iptables";
    ASAKO_IP6TABLES = "${pkgs.iptables}/bin/ip6tables";
  };
  tunDnsUp = pkgs.writeShellScript "sing-box-tun-dns-up" ''
    set -euo pipefail
    for _ in $(${pkgs.coreutils}/bin/seq 1 150); do
      if ${pkgs.iproute2}/bin/ip link show dev singtun0 >/dev/null 2>&1; then
        printf 'nameserver 198.18.0.2\n' | ${pkgs.openresolv}/bin/resolvconf -x -a singtun0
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
with lib;

{
  options.my.asakoProxy = {
    enable = mkOption {
      type = types.bool;
      default = true;
      description = "Install and run Asako's sing-box localhost proxy.";
    };
    defaultEnabled = mkOption {
      type = types.bool;
      default = false;
      description = "Enable Asako's sing-box TUN routing at boot.";
    };
  };

  config = mkIf config.my.asakoProxy.enable {
    systemd.services.sing-box-proxy = {
      description = "Asako local sing-box proxy";
      wantedBy = [ "multi-user.target" ];
      after = [ "network-online.target" ];
      wants = [ "network-online.target" ];
      # Rule-set downloads can fail while networking is reconfigured during a
      # switch. Keep retrying after connectivity returns instead of giving up.
      startLimitIntervalSec = 0;
      serviceConfig = {
        ExecStart = "${pkgs.sing-box}/bin/sing-box run -c ${config.sops.templates."sing-box-proxy.json".path}";
        Restart = "on-failure";
        RestartSec = "5s";
        User = "root";
        CapabilityBoundingSet = "CAP_NET_ADMIN CAP_NET_BIND_SERVICE";
        AmbientCapabilities = "CAP_NET_ADMIN CAP_NET_BIND_SERVICE";
        NoNewPrivileges = true;
      };
    };
    systemd.services.sing-box-tun = {
      description = "Asako sing-box TUN routing";
      requires = [ "sing-box-proxy.service" ];
      after = [ "network-online.target" "sing-box-proxy.service" ];
      wants = [ "network-online.target" ];
      serviceConfig = {
        ExecStart = "${pkgs.sing-box}/bin/sing-box run -c ${config.sops.templates."sing-box-tun.json".path}";
        ExecStartPost = "+${tunDnsUp}";
        ExecStopPost = "+-${pkgs.openresolv}/bin/resolvconf -f -d singtun0";
        Restart = "on-failure";
        User = "root";
        CapabilityBoundingSet = "CAP_NET_ADMIN CAP_NET_BIND_SERVICE";
        AmbientCapabilities = "CAP_NET_ADMIN CAP_NET_BIND_SERVICE";
        NoNewPrivileges = true;
      };
    };
    systemd.services.asako-proxy-restore = {
      description = "Restore Asako TUN routing choice";
      wantedBy = [ "multi-user.target" ];
      after = [ "network-online.target" "sing-box-proxy.service" "asako-proxy-hk-guard.service" "tailscaled.service" ];
      requires = [ "sing-box-proxy.service" "asako-proxy-hk-guard.service" ];
      wants = [ "network-online.target" ];
      environment = stateEnvironment;
      serviceConfig = {
        Type = "oneshot";
        ExecStart = "${pkgs.python3}/bin/python ${./proxy-state.py} restore ${if config.my.asakoProxy.defaultEnabled then "amane" else "off"}";
      };
    };
    systemd.services.asako-proxy-hk-guard = {
      description = "Guard Asako tailnet routes before native Tailscale starts";
      wantedBy = [ "tailscaled.service" ];
      requiredBy = [ "tailscaled.service" ];
      before = [ "tailscaled.service" ];
      environment = stateEnvironment;
      serviceConfig = {
        Type = "oneshot";
        RemainAfterExit = true;
        ExecStart = "${pkgs.python3}/bin/python ${./proxy-state.py} guard";
      };
    };
    systemd.services.asako-proxy-enable = {
      description = "Enable Asako TUN routing";
      environment = stateEnvironment;
      serviceConfig = {
        Type = "oneshot";
        ExecStart = "${pkgs.python3}/bin/python ${./proxy-state.py} amane";
      };
    };
    systemd.services.asako-proxy-disable = {
      description = "Disable Asako TUN routing";
      environment = stateEnvironment;
      serviceConfig = {
        Type = "oneshot";
        ExecStart = "${pkgs.python3}/bin/python ${./proxy-state.py} off";
      };
    };
    systemd.services.asako-proxy-sachi = {
      description = "Route Asako TUN traffic through Sachi";
      environment = stateEnvironment;
      serviceConfig = {
        Type = "oneshot";
        ExecStart = "${pkgs.python3}/bin/python ${./proxy-state.py} sachi";
      };
    };
    systemd.services.asako-proxy-michiru = {
      description = "Route Asako traffic through Michiru's Hong Kong TUN";
      environment = stateEnvironment;
      serviceConfig = {
        Type = "oneshot";
        ExecStart = "${pkgs.python3}/bin/python ${./proxy-state.py} michiru";
      };
    };
    # Runs only while the Michiru TUN does: started and stopped along with it.
    systemd.services.asako-proxy-hk-watchdog = {
      description = "Recover Asako's Michiru TUN when a relay path gets stuck";
      wantedBy = [ "sing-box-hk-tun.service" ];
      bindsTo = [ "sing-box-hk-tun.service" ];
      after = [ "sing-box-hk-tun.service" ];
      environment = {
        ASAKO_CURL = "${pkgs.curl}/bin/curl";
        ASAKO_SS = "${pkgs.iproute2}/bin/ss";
      };
      serviceConfig = {
        ExecStart = "${pkgs.python3}/bin/python ${./hk-watchdog.py}";
        RuntimeDirectory = "asako-hk-watchdog";
        RuntimeDirectoryPreserve = true;
        Restart = "on-failure";
        RestartSec = "30s";
        NoNewPrivileges = true;
        ProtectSystem = "strict";
        ProtectHome = true;
      };
    };
    systemd.services.asako-proxy-hk-recover = {
      description = "Restart Asako's stuck Michiru TUN";
      environment = stateEnvironment;
      serviceConfig = {
        Type = "oneshot";
        ExecStart = "${pkgs.python3}/bin/python ${./proxy-state.py} recover";
      };
    };

    security.polkit = {
      enable = true;
      extraConfig = ''
        polkit.addRule(function(action, subject) {
          if (
            action.id == "org.freedesktop.systemd1.manage-units" &&
            subject.isInGroup("wheel") &&
            (action.lookup("verb") == "start" || action.lookup("verb") == "restart") &&
            (
              action.lookup("unit") == "asako-proxy-enable.service" ||
              action.lookup("unit") == "asako-proxy-disable.service" ||
              action.lookup("unit") == "asako-proxy-sachi.service" ||
              action.lookup("unit") == "asako-proxy-michiru.service"
            )
          ) {
            return polkit.Result.YES;
          }
        });
      '';
    };
  };
}
