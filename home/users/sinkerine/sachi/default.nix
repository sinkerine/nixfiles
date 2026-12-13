{ config, pkgs, ... }:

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
    daemon.hostnames = [ "paeso.sachi.m.mado.moe" ];
    integrations.enable = true;
  };

  programs.zsh.shellAliases = {
    snh = "switch-nix-home.sh";
    sno = "switch-nix-os.sh";
  };

  my.programs.baidupcs-go.enable = true;

  home.packages = with pkgs; [ nodejs ];
}
