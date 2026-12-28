{ config, pkgs, ... }:

{
  home.stateVersion = "26.05";

  imports = [ ../common ];

  my.profiles.trusted.enable = true;

  services.agent-artifacts = {
    enable = true;
    mode = "client";
    enablePiExtension = true;
    publicUrl = "https://artifacts.sachi.m.mado.moe";
    serviceUrl = "https://artifacts.sachi.m.mado.moe";
  };

  my.programs.paseo = {
    enable = true;
    daemon.enable = true;
    desktop.enable = true;
    integrations.enable = true;
  };

  my.essentials.gui = {
    enable = true;
    enableKeepassxcQuickUnlock = true;
  };

  my.programs.set-theme.push = {
    enable = true;
    sopsKeyFile = ./theme-push.key;
  };

  home.packages = with pkgs; [ radeontop ];

  my.display.monitors = {
    one = {
      output = "eDP-1";
      wallpaper = "${config.home.homeDirectory}/Pictures/wallpapers/yande_128733_dress_kagome_keroq_minakami_yuki_smoking_subarashiki_hibi_thighhighs@2x.png";
    };
  };
  my.display.scale = 1.25;
  my.programs.foot.fontSize = 8;
}
