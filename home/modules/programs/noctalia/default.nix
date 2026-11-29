{
  config,
  lib,
  pkgs,
  hostname,
  ...
}:

let
  noctaliaUnwrapped = pkgs.noctalia.overrideAttrs (old: {
    patches = (old.patches or [ ]) ++ [ ./screenshot-open.patch ];
    # Use a dedicated PAM service without pam_fprintd so password unlock does
    # not block behind PAM's fingerprint prompt while Noctalia drives fprintd.
    # Switch to `-Dpam_service=noctalia` once nixpkgs Noctalia carries that option.
    postPatch = (old.postPatch or "") + ''
      substituteInPlace src/shell/lockscreen/lock_screen.cpp \
        --replace-fail 'const std::string pamService = "login";' \
                       'const std::string pamService = "noctalia";'
    '';
  });
  # Noctalia's IPC client defaults to wayland-0 when WAYLAND_DISPLAY is unset,
  # while Niri typically serves wayland-1. Auto-discover the single active
  # Noctalia socket for `noctalia msg` so IPC works over SSH and inside tmux.
  noctaliaWrapper = pkgs.writeShellScript "noctalia" ''
    if [ "''${1:-}" = "msg" ] && [ -z "''${WAYLAND_DISPLAY:-}" ]; then
      runtime_dir="''${XDG_RUNTIME_DIR:-/run/user/$(${pkgs.coreutils}/bin/id -u)}"
      found=""
      count=0
      for sock in "$runtime_dir"/noctalia-*.sock; do
        [ -S "$sock" ] || continue
        case "$sock" in
          */noctalia-dmenu-*.sock) continue ;;
        esac
        found="$sock"
        count=$((count + 1))
      done
      if [ "$count" -eq 1 ]; then
        base="''${found##*/noctalia-}"
        export XDG_RUNTIME_DIR="$runtime_dir"
        export WAYLAND_DISPLAY="''${base%.sock}"
      fi
    fi
    exec "${noctaliaUnwrapped}/bin/noctalia" "$@"
  '';
  noctaliaWrapped = pkgs.symlinkJoin {
    name = "noctalia-wrapped";
    paths = [ noctaliaUnwrapped ];
    postBuild = ''
      rm "$out/bin/noctalia"
      ln -s "${noctaliaWrapper}" "$out/bin/noctalia"
    '';
    meta.mainProgram = "noctalia";
  };
  noctalia = lib.getExe config.programs.noctalia.package;
  niriActiveWorkspacePlugin = ./niri-active-workspace;
  syncSystemAppearance = pkgs.writeShellScript "sync-noctalia-system-appearance" ''
    set -eu

    # The change hook supplies the resolved app mode; query it on startup.
    mode="''${NOCTALIA_THEME_MODE:-$(${noctalia} msg theme-mode-get)}"
    case "$mode" in
      dark|light)
        ${lib.getExe pkgs.dconf} write /org/gnome/desktop/interface/color-scheme "'prefer-$mode'"
        NOCTALIA_THEME_MODE="$mode" ${config.home.homeDirectory}/local/bin/reload-theme.sh
        ;;
      *)
        echo "Unexpected Noctalia theme mode: $mode" >&2
        exit 1
        ;;
    esac
  '';
  setNoctaliaWallpapers = pkgs.writeShellScript "set-noctalia-wallpapers" ''
    set -eu

    set_wallpaper() {
      output="$(${lib.getExe pkgs.niri} msg --json outputs | ${lib.getExe pkgs.jq} -r --arg output "$1" \
        '.[$output] // empty | .name // $output' | head -n 1)"
      if [ -n "$output" ]; then
        ${noctalia} msg wallpaper-set "$output" "$2"
      fi
    }

    ${lib.concatMapStringsSep "\n" (monitor: ''
      set_wallpaper \
        ${lib.escapeShellArg (lib.removePrefix "desc:" monitor.output)} \
        ${lib.escapeShellArg monitor.wallpaper}
    '') (lib.attrValues config.my.display.monitors)}
  '';
in
{
  # Local source overrides the community copy for a multi-monitor bug:
  # Noctalia 5.0.0 drops bar output context from async/stream callbacks.
  # Remove this override when the upstream plugin or Noctalia carries the fix.
  home.file = {
    ".local/share/noctalia/plugins/niri-active-workspace/plugin.toml".source =
      "${niriActiveWorkspacePlugin}/plugin.toml";
    ".local/share/noctalia/plugins/niri-active-workspace/widget.luau".source =
      "${niriActiveWorkspacePlugin}/widget.luau";
    ".local/share/noctalia/plugins/niri-active-workspace/translations/en.json".source =
      "${niriActiveWorkspacePlugin}/translations/en.json";
  };

  my.essentials.gui.enablePolkitAgent = false;

  programs.noctalia = {
    enable = true;
    package = noctaliaWrapped;
    systemd.enable = true;
    settings = {
      plugins.enabled = [ "salemsayed/niri-active-workspace" ];
      theme.mode = "auto";
      shell = {
        font_family = "sans-serif";
        time_format = "{:%H:%M}";
        date_format = "%Y/%m/%d %a";
        polkit_agent = true;
        clipboard_enabled = true;
        clipboard_history_max_entries = 100;
        screenshot.directory = "${config.home.homeDirectory}/Screenshots";
        launcher.providers.windows = {
          prefix = "win";
          global = false;
        };
      };
      wallpaper = {
        enabled = true;
        directory = "${config.home.homeDirectory}/Pictures/wallpapers";
        default.path = config.my.display.monitors.one.wallpaper;
      };
      notification = {
        enable_daemon = true;
        show_app_name = true;
        show_actions = true;
        # Noctalia 5.1 replaced the legacy `filters` array with named filter
        # tables. Keep a catch-all so external notifications stay visible for
        # 15 seconds, including desktop notifications.
        filter_order = [ "reloaded-script" "default" ];
        filter.reloaded-script = {
          enabled = true;
          match_content = "Reloaded script";
          show_toast = false;
          save_history = false;
          play_sound = false;
        };
        filter.default = {
          enabled = true;
          match_content = ".*";
          override_duration = 15000;
        };
      };
      osd.kinds = {
        keyboard_layout = false;
        media = false;
        privacy = false;
      };
      lockscreen = {
        enabled = true;
        wallpaper = "${config.home.homeDirectory}/Pictures/lockscreens/yurucamp1@2x.png";
      };
      nightlight = {
        enabled = true;
        temperature_day = 4800;
        temperature_night = 3900;
      };
      location = {
        custom_schedule = true;
        sunrise = "07:00";
        sunset = "17:00";
      };
      bar.main = {
        position = "top";
        thickness = 36;
        margin_ends = 0;
        margin_edge = 0;
        radius = 0;
        start = [
          "cpu"
          "memory"
          "disk"
          "network"
          "network_rx"
          "network_tx"
          "volume"
        ];
        center = [ "salemsayed/niri-active-workspace:active-workspace" ];
        end = [
          "media"
          "clock"
        ]
        ++ lib.optional (hostname == "asako") "battery"
        ++ [
          "tray"
          "notifications"
          "clipboard"
          "control-center"
          "session"
        ];
      };
      widget = {
        clock.format = "{:%Y/%m/%d %a %H:%M}";
        "salemsayed/niri-active-workspace:active-workspace".label_mode = "name";
        cpu = {
          type = "sysmon";
          stat = "cpu_usage";
          show_value = true;
        };
        memory = {
          type = "sysmon";
          stat = "ram_pct";
          show_value = true;
        };
        disk = {
          type = "sysmon";
          stat = "disk_free";
          path = "/";
          show_value = true;
        };
        network_rx = {
          type = "sysmon";
          stat = "net_rx";
          show_value = true;
        };
        network_tx = {
          type = "sysmon";
          stat = "net_tx";
          show_value = true;
        };
      };
      hooks = {
        started = [
          "${setNoctaliaWallpapers}"
          "${syncSystemAppearance}"
        ];
        theme_mode_changed = [ "${syncSystemAppearance}" ];
      };
    };
  };

  systemd.user.services = {
    noctalia-lock = {
      Unit = {
        Description = "Lock screen with Noctalia";
        After = [ "noctalia.service" ];
      };
      Service = {
        Type = "oneshot";
        ExecStart = "${noctalia} msg session lock";
      };
    };
    fcitx5-daemon = {
      Unit = {
        After = lib.mkOverride 40 [ "graphical-session.target" ];
        PartOf = lib.mkOverride 40 [ "graphical-session.target" ];
      };
      Install.WantedBy = lib.mkOverride 40 [ "graphical-session.target" ];
    };
    syncthingtray = {
      Unit = {
        After = lib.mkOverride 40 [ "graphical-session.target" ];
        PartOf = lib.mkOverride 40 [ "graphical-session.target" ];
      };
      Install.WantedBy = lib.mkOverride 40 [ "graphical-session.target" ];
    };
  };

  programs.wofi.enable = lib.mkForce false;
  my.programs.networkmanager-dmenu.enable = lib.mkForce false;
  my.services.copyq.enable = lib.mkForce false;
  my.services.network-manager-applet.enable = lib.mkForce false;
}
