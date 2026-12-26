{ config, lib, pkgs, ... }:

{
  home.stateVersion = "26.05";

  imports = [ ../common ];

  my.profiles.trusted.enable = true;

  # Server for all hosts (Traefik route in hosts/sachi) and local client.
  services.agent-artifacts = {
    enable = true;
    mode = "server";
    enablePiExtension = true;
    bindAddress = "127.0.0.1";
    port = 4317;
    publicUrl = "https://artifacts.sachi.m.mado.moe";
    serviceUrl = "http://127.0.0.1:4317";
  };

  my.programs.paseo = {
    enable = true;
    daemon.enable = true;
    daemon.hostnames = [ "paseo.sachi.m.mado.moe" ];
    integrations.enable = true;
  };

  programs.zsh.shellAliases = {
    snh = "switch-nix-home.sh";
    sno = "switch-nix-os.sh";
  };

  my.programs.baidupcs-go.enable = true;

  my.programs.qex = {
    cpuBudget = "50%";
    memoryBudget = "50%";
  };

  # Load the passphrase-protected ~/.ssh/id_ed25519 into the shared
  # $XDG_RUNTIME_DIR/ssh-agent (also used by Paseo agents) on the first
  # interactive zsh login. keychain 3 would spawn a separate agent instead.
  programs.zsh.initContent = lib.mkAfter ''
    if [[ -o interactive && -t 0 && -S "$SSH_AUTH_SOCK" && -f ~/.ssh/id_ed25519 ]]; then
      ssh-add -l >/dev/null 2>&1
      [[ $? -eq 1 ]] && ssh-add ~/.ssh/id_ed25519
    fi
  '';

  home.packages = with pkgs; [ nodejs ];
}
