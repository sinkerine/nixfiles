{ config, lib, pkgs, ... }:

let
  # Everything the units run comes from this profile, built by the proxy flake
  # (../../proxy) and updated on its own with `asako-proxy update`.
  profile = "/nix/var/nix/profiles/asako-proxy";
  bundle = pkgs.callPackage ../../proxy/asako.nix { };
  hardening = {
    User = "root";
    CapabilityBoundingSet = "CAP_NET_ADMIN CAP_NET_BIND_SERVICE";
    AmbientCapabilities = "CAP_NET_ADMIN CAP_NET_BIND_SERVICE";
    NoNewPrivileges = true;
  };
  # `+`: the age key belongs to a user, which needs more than these capabilities.
  singBox = name: directory: hardening // {
    RuntimeDirectory = directory;
    RuntimeDirectoryMode = "0700";
    ExecStartPre = "+${profile}/prepare ${name} /run/${directory}/config.json";
    ExecStart = "${profile}/sing-box run -c /run/${directory}/config.json";
    Restart = "on-failure";
  };
  tunDns = interface: {
    ExecStartPost = "+${profile}/dns-up ${interface}";
    ExecStopPost = "+-${profile}/dns-down ${interface}";
  };
  stateUnit = description: choice: {
    inherit description;
    serviceConfig = { Type = "oneshot"; ExecStart = "${profile}/state ${choice}"; };
  };
  # Runs as root. Installs a bundle already built by the calling user, then
  # restarts what is running. Detached, since this can drop the caller's SSH.
  activate = pkgs.writeShellScriptBin "asako-proxy-activate" ''
    set -euo pipefail
    export PATH=${lib.makeBinPath [ pkgs.coreutils config.systemd.package config.nix.package ]}
    bundle="''${1:-}"
    if [[ ! "$bundle" =~ ^/nix/store/[a-z0-9]{32}-asako-proxy$ ]]; then
      echo "usage: asako-proxy-activate /nix/store/<hash>-asako-proxy" >&2
      exit 2
    fi
    if [ "$(readlink -f ${profile})" = "$bundle" ]; then
      echo "Already active: $bundle"
      exit 0
    fi
    nix-env -p ${profile} --set "$bundle"
    exec systemd-run --quiet --collect --wait --pipe --unit=asako-proxy-reload ${reload}
  '';
  reload = pkgs.writeShellScript "asako-proxy-reload" ''
    set -euo pipefail
    export PATH=${lib.makeBinPath [ pkgs.coreutils config.systemd.package ]}
    choice="$(cat /var/lib/asako-proxy/state 2>/dev/null || echo off)"
    # Also restarts sing-box-tun.service if it is running (Requires=).
    systemctl restart sing-box-proxy.service
    case "$choice" in
      on|amane) systemctl restart asako-proxy-enable.service ;;
      sachi) systemctl restart asako-proxy-sachi.service ;;
      hk|michiru)
        # The tailnet guard stays in place while the TUN is down.
        systemctl stop sing-box-hk-tun.service
        systemctl restart asako-proxy-michiru.service ;;
    esac
  '';
  cli = pkgs.writeShellApplication {
    name = "asako-proxy";
    runtimeInputs = with pkgs; [ systemd coreutils ];
    text = ''
      case "''${1:-}" in
        amane|on) systemctl restart asako-proxy-enable.service ;;
        sachi) systemctl restart asako-proxy-sachi.service ;;
        michiru) systemctl restart asako-proxy-michiru.service ;;
        off) systemctl restart asako-proxy-disable.service ;;
        update)
          bundle="$(nix build --no-link --print-out-paths 'git+file:///nixfiles?dir=proxy#asako')"
          sudo -n /run/current-system/sw/bin/asako-proxy-activate "$bundle"
          ;;
        status)
          systemctl status --no-pager sing-box-tun.service || true
          systemctl status --no-pager sing-box-hk-tun.service || true
          echo "Bundle: $(readlink -f ${profile})"
          if [ -f /var/lib/asako-proxy/state ]; then
            echo "Boot choice: $(cat /var/lib/asako-proxy/state)"
          else
            echo "Boot choice: ${if config.my.asakoProxy.defaultEnabled then "amane" else "off"} (default)"
          fi
          ;;
        *) echo "Usage: asako-proxy off|amane|sachi|michiru|status|update" >&2; exit 2 ;;
      esac
    '';
  };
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
    environment.systemPackages = [ cli activate ];

    # First install only; later versions come from `asako-proxy update`.
    system.activationScripts.asakoProxyProfile = ''
      if [ ! -e ${profile} ]; then
        ${config.nix.package}/bin/nix-env -p ${profile} --set ${bundle}
      fi
    '';

    systemd.services.sing-box-proxy = {
      description = "Asako local sing-box proxy";
      wantedBy = [ "multi-user.target" ];
      after = [ "network-online.target" ];
      wants = [ "network-online.target" ];
      # Rule-set downloads can fail while networking is reconfigured during a
      # switch. Keep retrying after connectivity returns instead of giving up.
      startLimitIntervalSec = 0;
      serviceConfig = singBox "proxy" "sing-box-proxy" // { RestartSec = "5s"; };
    };
    systemd.services.sing-box-tun = {
      description = "Asako sing-box TUN routing";
      requires = [ "sing-box-proxy.service" ];
      after = [ "network-online.target" "sing-box-proxy.service" ];
      wants = [ "network-online.target" ];
      serviceConfig = singBox "tun" "sing-box-tun" // tunDns "singtun0";
    };
    systemd.services.sing-box-hk-tun = {
      description = "Asako Hong Kong sing-box TUN routing";
      after = [ "network-online.target" ];
      wants = [ "network-online.target" ];
      # Rule-set downloads can fail before Wi-Fi is up on boot. Keep retrying
      # instead of hitting systemd's start limit before connectivity returns.
      startLimitIntervalSec = 0;
      serviceConfig = singBox "michiru" "asako-hk" // tunDns "singtun-hk0" // {
        # Holds the rule-set cache, so a start does not depend on downloads.
        StateDirectory = "asako-hk";
        StateDirectoryMode = "0700";
        RestartSec = "3s";
      };
    };
    systemd.services.asako-proxy-restore = {
      description = "Restore Asako TUN routing choice";
      wantedBy = [ "multi-user.target" ];
      after = [ "network-online.target" "sing-box-proxy.service" "asako-proxy-hk-guard.service" "tailscaled.service" ];
      requires = [ "sing-box-proxy.service" "asako-proxy-hk-guard.service" ];
      wants = [ "network-online.target" ];
      serviceConfig = {
        Type = "oneshot";
        ExecStart = "${profile}/state restore ${if config.my.asakoProxy.defaultEnabled then "amane" else "off"}";
      };
    };
    systemd.services.asako-proxy-hk-guard = {
      description = "Guard Asako tailnet routes before native Tailscale starts";
      wantedBy = [ "tailscaled.service" ];
      requiredBy = [ "tailscaled.service" ];
      before = [ "tailscaled.service" ];
      # Stopping this would stop tailscaled with it, and a switch would not
      # start tailscaled again.
      restartIfChanged = false;
      serviceConfig = { Type = "oneshot"; RemainAfterExit = true; ExecStart = "${profile}/state guard"; };
    };
    systemd.services.asako-proxy-enable = stateUnit "Enable Asako TUN routing" "amane";
    systemd.services.asako-proxy-disable = stateUnit "Disable Asako TUN routing" "off";
    systemd.services.asako-proxy-sachi = stateUnit "Route Asako TUN traffic through Sachi" "sachi";
    systemd.services.asako-proxy-michiru = stateUnit "Route Asako traffic through Michiru's Hong Kong TUN" "michiru";
    systemd.services.asako-proxy-hk-recover = stateUnit "Restart Asako's stuck Michiru TUN" "recover";
    # Runs only while the Michiru TUN does: started and stopped along with it.
    systemd.services.asako-proxy-hk-watchdog = {
      description = "Recover Asako's Michiru TUN when a relay path gets stuck";
      wantedBy = [ "sing-box-hk-tun.service" ];
      bindsTo = [ "sing-box-hk-tun.service" ];
      after = [ "sing-box-hk-tun.service" ];
      serviceConfig = {
        ExecStart = "${profile}/watchdog";
        RuntimeDirectory = "asako-hk-watchdog";
        RuntimeDirectoryPreserve = true;
        Restart = "on-failure";
        RestartSec = "30s";
        NoNewPrivileges = true;
        ProtectSystem = "strict";
        ProtectHome = true;
      };
    };

    # Same trust as the passwordless `nixos-rebuild switch` in ./default.nix.
    security.sudo.extraRules = [ {
      users = [ "sinkerine" ];
      commands = [ {
        command = "/run/current-system/sw/bin/asako-proxy-activate /nix/store/*";
        options = [ "NOPASSWD" ];
      } ];
    } ];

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
