{ config, pkgs, ... }:

let
  receiveTheme = pkgs.writeShellScript "receive-theme" ''
    case "$SSH_ORIGINAL_COMMAND" in
      light|dark) ;;
      *) echo "Expected light or dark" >&2; exit 1 ;;
    esac
    export NOCTALIA_THEME_MODE="$SSH_ORIGINAL_COMMAND"
    # Log to the journal so reloaded daemons cannot hold the SSH session open.
    exec ${pkgs.systemd}/bin/systemd-cat -t receive-theme \
      ${config.users.users.sinkerine.home}/local/bin/reload-theme.sh </dev/null
  '';
in {
  # Pushed by home/modules/programs/set-theme/push.nix.
  users.users.sinkerine.openssh.authorizedKeys.keys = [
    ''restrict,command="${receiveTheme}" ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIORNGxJbsf0lHYggeEsNDGOlAjrB9C4iyLqTUzixnRNQ theme-push@asako''
  ];
}
