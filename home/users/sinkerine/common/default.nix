{
  config,
  ...
}:

{
  home = rec {
    username = "sinkerine";
    homeDirectory = "/home/${username}";
  };

  imports = [ ../../../common/baseline.nix ];

  home.sessionVariables.GRADLE_USER_HOME = "${config.xdg.cacheHome}/gradle";
  systemd.user.sessionVariables.GRADLE_USER_HOME = config.home.sessionVariables.GRADLE_USER_HOME;

  home.sessionVariables.XDG_CONFIG_HOME = config.xdg.configHome;
  systemd.user.sessionVariables.XDG_CONFIG_HOME = config.home.sessionVariables.XDG_CONFIG_HOME;

  home.sessionVariables.SOPS_DECRYPTION_ORDER = "age,pgp";
  systemd.user.sessionVariables.SOPS_DECRYPTION_ORDER = config.home.sessionVariables.SOPS_DECRYPTION_ORDER;

  # One agent shared by terminals, GUI apps, and user services. Home Manager
  # exports $XDG_RUNTIME_DIR/ssh-agent while preserving forwarded SSH agents.
  services.ssh-agent.enable = true;
  systemd.user.services.ssh-agent.Service.Restart = "on-failure";
  # Services do not source the shell initialization that exports this socket.
  systemd.user.sessionVariables.SSH_AUTH_SOCK = "$XDG_RUNTIME_DIR/ssh-agent";

  programs.git = {
    enable = true;
    ignores = [
      # Pi tools keep runtime state in .pi; only shared project commands belong in Git.
      "**/.pi/*"
      "!**/.pi/prompts/"
    ];
    settings = {
      user.name = "sinkerine";
      user.email = "git@15cm.net";
      core.excludesFile = "${config.xdg.configHome}/git/ignore";
      pull.rebase = true;
      init.defaultBranch = "main";
    };
  };


}
