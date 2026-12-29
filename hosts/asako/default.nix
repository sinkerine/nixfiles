{
  config,
  pkgs,
  lib,
  mylib,
  hostname,
  ...
}:

with lib;

{
  system.stateVersion = "22.05";
  # TUN routing starts off; choose `asako-proxy off|amane|sachi|michiru`.
  my.asakoProxy.defaultEnabled = false;
  imports = [
    ./hardware-configuration.nix
    ../common/baseline.nix
    ../common/boot-loader.nix
    ../common/users.nix
    ../common/trusted.nix
    ../makina/exporter.nix
    ./proxy-options.nix
    ../modules/services/networking/regional-proxy/default.nix
  ];

  environment.systemPackages = with pkgs; [
    easyrsa
    brightnessctl
    # Registers share/polkit-1/actions/org.keepassxc.KeePassXC.policy for Quick Unlock.
    keepassxc
    sing-box
    (pkgs.writeShellApplication {
      name = "asako-sing-box-android-profiles";
      text = ''
        exec makina-sing-box-android-profiles "$@"
      '';
    })
  ];

  programs.proxychains = {
    enable = true;
    package = pkgs.proxychains-ng;
    chain.type = "strict";
    proxyDNS = true;
    proxies.xray-http = {
      enable = true;
      type = "http";
      host = "127.0.0.1";
      port = 10808;
    };
  };

  sops = {
    defaultSopsFile = ./secrets.yaml;
    secrets = {
      hashedPassword.neededForUsers = true;
    };
    age = {
      keyFile = "/keys/age/${hostname}.txt";
      sshKeyPaths = [ ];
    };
    # https://github.com/Mic92/sops-nix/issues/167
    gnupg.sshKeyPaths = [ ];
  };

  services.openssh = {
    enable = true;
    settings = {
      PasswordAuthentication = false;
      KbdInteractiveAuthentication = false;
      PermitRootLogin = "prohibit-password";
    };
    extraConfig = ''
      AllowUsers *@100.64.*.*
      AllowUsers *@fd7a:115c:a1e0::/48
      AllowUsers *@192.168.88.*
    '';
  };

  boot.kernelPackages = mkForce pkgs.linuxPackages_6_18;
  # Work around amdgpu eDP/display hangs by disabling Panel Self Refresh.
  boot.kernelParams = [ "amdgpu.dcdebugmask=0x10" ];
  my.essentials.zfs = {
    enable = true;
    enableZed = true;
    enableZfsUnstable = true;
    arcMaxBytes = 8 * 1024 * 1024 * 1024;
  };
  my.essentials.gui.enable = true;

  networking = {
    hostName = hostname;
    domain = "mado.moe";
    # sing-box's TUN TCP stack accepts connections on its virtual interface.
    firewall.trustedInterfaces = [ "singtun0" "singtun-hk0" ];
    networkmanager = {
      enable = true;
      # Defaults for new and unmanaged profiles. Existing saved Wi-Fi profiles
      # retain their own IPv6 method and may need a one-time profile update.
      settings.connection = {
        "ipv6.method" = "auto";
        "ipv6.may-fail" = true;
      };
    };
  };

  services.automatic-timezoned.enable = true;
  services.fwupd.enable = true;
  services.udisks2.enable = true;

  # Keep agent-driven activation scoped to this host and flake target.
  security.sudo.extraRules = [
    {
      users = [ "sinkerine" ];
      commands = [
        {
          command = "/run/current-system/sw/bin/nixos-rebuild switch --flake /nixfiles\\#asako";
          options = [ "NOPASSWD" ];
        }
      ];
    }
  ];
  services.kmonad = {
    enable = true;
    keyboards = {
      laptop = {
        device = "/dev/input/by-path/platform-i8042-serio-0-event-kbd";
        defcfg = {
          enable = true;
          fallthrough = true;
          allowCommands = false;
        };
        config = builtins.readFile ./kmonad/laptop.kbd;
      };
    };
  };
  systemd.services.kmonad-laptop.serviceConfig = {
    Restart = "always";
    RestartSec = "5";
  };

  # Disable the Radeon outputs in Pipewire so that the laptop speaker is selected by default.
  services.pipewire.wireplumber.extraConfig = {
    "disable-radeon-devices" = {
      "monitor.alsa.rules" = [
        {
          "matches" = [ { "device.name" = "alsa_card.pci-0000_63_00.1"; } ];
          "actions" = {
            "update-props" = {
              "device.disabled" = true;
            };
          };
        }
      ];
    };
  };

  # Laptop backlight brightness control via brightnessctl package
  # Laptop battery
  services.upower.enable = true;
  programs.virt-manager.enable = true;
  virtualisation.spiceUSBRedirection.enable = true;

  my.services.lock = {
    enable = true;
    lockService = "noctalia-lock.service";
  };

  services.logind.settings.Login = mkForce {
    HandleLidSwitch = "suspend";
    HandleLidSwitchDocked = "suspend";
    HandleLidSwitchExternalPower = "ignore";
  };

  my.services.zrepl = {
    enable = true;
    ports = { inherit (config.my.ports.zrepl.asako) push; };
    configTemplateFile = ./zrepl/zrepl.yaml.jinja;
    sopsCertFile = ./zrepl/asako.m.mado.moe.crt;
    sopsKeyFile = ./zrepl/asako.m.mado.moe.key;
  };

  my.services.tailscale = {
    enable = true;
    useRoutingFeatures = "client";
  };
  my.services.gateway = {
    enable = true;
    enableDocker = true;
    enableIPv6 = true;
    # Roaming interfaces are not trusted LANs. Tailscale and loopback remain
    # explicitly allowed by the gateway base policy.
    ipv6Interface = null;
    internalDomain = "${hostname}.m.mado.moe";
    lanOnlyIpRanges = [ config.my.ip.ranges.local config.my.ip.ranges.tailscale ];
  };
  my.services.smartd.enable = true;
  my.services.metrics = {
    enable = true;
    enableScrapeSmartctl = true;
  };
}
