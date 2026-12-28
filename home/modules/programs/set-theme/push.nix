{ pkgs, config, lib, ... }:

let
  cfg = config.my.programs.set-theme.push;
  host = "sachi.m.mado.moe";
  knownHosts = pkgs.writeText "theme-push-known-hosts" ''
    ${host} ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIMJMOxDwcipjzUBd2zQwUEL/6Eiatp1MzufLx/PUf15P
  '';
  # Read the mode on every attempt so a retry never sends a stale value.
  pushTheme = pkgs.writeShellScript "push-theme" ''
    set -eu
    read -r mode < "${config.xdg.stateHome}/theme-mode"
    exec ${pkgs.openssh}/bin/ssh -F /dev/null -nT \
      -i "${config.sops.secrets.themePushKey.path}" \
      -o IdentitiesOnly=yes -o IdentityAgent=none -o BatchMode=yes \
      -o ConnectTimeout=5 -o StrictHostKeyChecking=yes \
      -o UserKnownHostsFile=${knownHosts} -o GlobalKnownHostsFile=/dev/null \
      sinkerine@${host} "$mode"
  '';
in {
  options.my.programs.set-theme.push = {
    enable = lib.mkEnableOption "pushing this host's theme mode to sachi";
    sopsKeyFile = lib.mkOption {
      type = lib.types.path;
      description = "SOPS-encrypted SSH key accepted by sachi's theme receiver.";
    };
  };

  config = lib.mkIf cfg.enable {
    sops.secrets.themePushKey = {
      format = "binary";
      sopsFile = cfg.sopsKeyFile;
    };

    # Runs on mode changes and Noctalia startup. Restarting replaces a running
    # or waiting push. The unit is not loaded yet during its first activation.
    my.programs.set-theme.reloadScript = lib.mkBefore ''
      ${pkgs.systemd}/bin/systemctl --user restart --no-block theme-push.service || true
    '';

    systemd.user.services.theme-push = {
      Unit = {
        Description = "Push theme mode to sachi";
        After = [ "sops-nix.service" ];
        StartLimitIntervalSec = 0;
      };
      Service = {
        Type = "oneshot";
        ExecStart = "${pushTheme}";
        TimeoutStartSec = 30;
        Restart = "on-failure";
        RestartSec = 15;
        RestartSteps = 5;
        RestartMaxDelaySec = 600;
      };
    };
  };
}
