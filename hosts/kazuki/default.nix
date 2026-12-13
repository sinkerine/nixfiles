{
  config,
  pkgs,
  lib,
  mylib,
  hostname,
  ...
}:

with lib;

let
  wanIf = "enp22s0";
  brIf = "vmbr0";

  hostIp = "192.168.88.29/24";
  gateway = "192.168.88.1";

  strataEnabled = false;
  strataCache = "/home/sinkerine/.cache/strata";
  strataModelName = "qwen3.6-35b-a3b-uncensored-iq4_xs";
  strataModelFile = "${strataCache}/models/qwen3.6-35b-a3b-uncensored-hauhaucs/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-IQ4_XS.gguf";
  strataPack = "${strataCache}/packs/qwen36-uncensored-iq4_xs";
  strataConfig = pkgs.writeText "strata-qwen36-uncensored-iq4-xs.json" (builtins.toJSON {
    exe = "${pkgs.strata}/bin/strata";
    args = [
      "--native"
      strataModelFile
      "--max-context"
      "131072"
      "--prefill"
      "512"
      "--mtp"
      "0"
      "--expert-vram"
      "1.8"
    ];
    cwd = "${pkgs.strata}/share/strata";
    tokenizer = "${strataPack}/tokenizer";
    model_name = strataModelName;
    arch = "qwen35moe";
    api_key = "lan-only";
    log = "/var/log/strata/server.log";
    lib_dirs = [ "${pkgs.cudaPackages_13_0.cudatoolkit}/lib" ];
    allowed_hosts = [ "strata.${hostname}.m.mado.moe" ];
    port = 8081;
    gpu = 0;
    gpus_asked = true;
    parallel = 1;
  });

  pkgsCuda = import pkgs.path {
    inherit (pkgs.stdenv.hostPlatform) system;
    config = {
      allowUnfree = true;
      cudaSupport = true;
    };
  };

in
{
  system.stateVersion = "22.05";
  imports = [
    ./hardware-configuration.nix
    ../modules/services/gateway/paseo.nix
    ../common/baseline.nix
    ../common/boot-loader.nix
    ../common/users.nix
    ../common/trusted.nix
    ../makina/exporter.nix
    ../modules/services/networking/regional-proxy
  ];

  environment.systemPackages = with pkgs; [
    easyrsa
    herdr
    i2c-tools
    nvidia-container-toolkit
    sing-box
  ];

  sops = {
    defaultSopsFile = ./secrets.yaml;
    secrets = {
      hashedPassword.neededForUsers = true;
      amaneXrayClientId = {
        owner = "root";
        group = "root";
        mode = "0400";
      };
      volcengineArkAPIKey = {
        sopsFile = ../../home/users/sinkerine/common/secrets.yaml;
        owner = "root";
        group = "root";
        mode = "0400";
      };
    };
    templates."comfyui-seedance.env" = {
      owner = "root";
      group = "root";
      mode = "0400";
      content = ''
        ARK_API_KEY=${config.sops.placeholder.volcengineArkAPIKey}
      '';
      restartUnits = [ "comfyui.service" ];
    };
    templates."sing-box-proxy.json" = {
      owner = "sing-box";
      group = "sing-box";
      mode = "0400";
      content = builtins.toJSON {
        log.level = "warn";
        inbounds = [
          {
            type = "socks";
            tag = "socks-in";
            listen = "127.0.0.1";
            listen_port = 10809;
          }
        ];
        outbounds = [
          {
            type = "vless";
            tag = "amane";
            server = "167.148.6.201";
            server_port = config.my.ports.xray.listen;
            uuid = config.sops.placeholder.amaneXrayClientId;
            flow = "xtls-rprx-vision";
            tls = {
              enabled = true;
              server_name = (builtins.fromJSON (builtins.readFile ../common/reality-primary-targets.json)).amane;
              utls = {
                enabled = true;
                fingerprint = "chrome";
              };
              reality = {
                enabled = true;
                public_key = "IM4pgDQbcql0ZIrzUWeU0HKE8GWbqsAV1t3c-PC20ks";
                short_id = "a1b2c3d4";
              };
            };
          }
        ];
        route.final = "amane";
      };
      restartUnits = [ "sing-box-proxy.service" ];
    };
    age = {
      keyFile = "/keys/age/${hostname}.txt";
      sshKeyPaths = [ ];
    };
    # https://github.com/Mic92/sops-nix/issues/167
    gnupg.sshKeyPaths = [ ];
  };

  users.users.root.hashedPasswordFile = config.sops.secrets.hashedPassword.path;

  users.users.sing-box = {
    group = "sing-box";
    isSystemUser = true;
  };
  users.groups.sing-box = { };

  systemd.services.sing-box-proxy = {
    description = "Amane SOCKS5 proxy";
    wantedBy = [ "multi-user.target" ];
    after = [ "network-online.target" ];
    wants = [ "network-online.target" ];
    serviceConfig = {
      ExecStart = "${pkgs.sing-box}/bin/sing-box run -c ${config.sops.templates."sing-box-proxy.json".path}";
      Restart = "on-failure";
      RestartSec = 5;
      User = "sing-box";
      Group = "sing-box";
      NoNewPrivileges = true;
      ProtectSystem = "strict";
      ProtectHome = true;
      PrivateTmp = true;
    };
  };

  services.openssh = {
    enable = true;
    settings = {
      PasswordAuthentication = false;
      KbdInteractiveAuthentication = false;
      PermitRootLogin = "no";
    };
  };

  boot.kernelPackages = mkForce pkgs.linuxPackages_6_18;
  # The unused MT7922 Wi-Fi adapter has blocked deep suspend.
  boot.blacklistedKernelModules = [ "mt7921e" ];
  my.essentials.zfs = {
    enable = true;
    enableZed = true;
    enableZfsUnstable = true;
    arcMaxBytes = 8 * 1024 * 1024 * 1024;
  };
  my.essentials.gui.enable = true;

  networking.useDHCP = false;
  networking.networkmanager.enable = false;
  networking.firewall.enable = mkForce false;

  systemd.network.enable = true;

  # Bridged traffic does not need bridge netfilter on this host and the
  # extra hooks noticeably slow large LAN transfers such as SMB mounts.
  boot.kernel.sysctl = {
    "net.bridge.bridge-nf-call-iptables" = 0;
    "net.bridge.bridge-nf-call-ip6tables" = 0;
    "net.bridge.bridge-nf-call-arptables" = 0;
  };

  systemd.network.netdevs."10-${brIf}" = {
    netdevConfig = {
      Name = brIf;
      Kind = "bridge";
    };
    bridgeConfig = {
      STP = false;
      ForwardDelaySec = 0;
    };
  };

  systemd.network.networks."10-${wanIf}" = {
    matchConfig.Name = wanIf;
    networkConfig = {
      Bridge = brIf;
      DHCP = "no";
      LinkLocalAddressing = "no";
      IPv6AcceptRA = false;
    };
  };

  systemd.network.networks."20-${brIf}" = {
    ipv6AcceptRAConfig.Token = "static:::29";
    matchConfig.Name = brIf;
    address = [ hostIp ];
    networkConfig = {
      DHCP = "no";
      DNS = [ gateway ];
      IPv6AcceptRA = true;
      LinkLocalAddressing = "ipv6";
    };
    routes = [
      {
        Gateway = gateway;
        GatewayOnLink = true;
      }
    ];
  };

  my.services.proxmox = {
    enable = false;
    ipAddress = "192.168.88.29";
    bridges = [ "vmbr0" ];
    enableDashboardProxy = true;
    fakeSubscription = {
      enable = true;
      blockRemoteChecks = true;
    };
  };

  # Keep agent-driven activation scoped to this host and flake target.
  security.sudo.extraRules = [
    {
      users = [ "sinkerine" ];
      commands = [
        {
          command = "/run/current-system/sw/bin/nixos-rebuild switch --flake /nixfiles\\#kazuki";
          options = [ "NOPASSWD" ];
        }
        {
          command = "/run/current-system/sw/bin/deploy *";
          options = [ "NOPASSWD" ];
        }
      ];
    }
  ];

  services.xserver.videoDrivers = [ "nvidia" ];
  hardware.nvidia = {
    package = config.boot.kernelPackages.nvidiaPackages.stable;
    modesetting.enable = true;
    powerManagement.enable = true;
    open = true;
  };
  hardware.nvidia-container-toolkit.enable = true;

  boot.kernelParams = [
    "acpi_enforce_resources=lax"
    "transparent_hugepage=never"
    # Trace udev events in both initrd and the real system. Useful when a
    # worker hangs while initrd udev is stopped during the stage-1 handoff.
    "rd.udev.log_level=debug"
    "udev.log_level=debug"
  ];
  hardware = {
    i2c = {
      enable = true;
    };
  };
  services.fwupd.enable = true;

  # Bound hangs while retaining debug logs needed to identify the worker and
  # device. The initrd instance stops during stage-1 handoff; the normal
  # instance stops during shutdown.
  boot.initrd.systemd.services.systemd-udevd.serviceConfig.TimeoutStopSec = 10;
  systemd.services.systemd-udevd.serviceConfig.TimeoutStopSec = 10;

  my.services.zrepl = {
    enable = true;
    ports = { inherit (config.my.ports.zrepl.kazuki) push; };
    configTemplateFile = ./zrepl/zrepl.yaml.jinja;
    sopsCertFile = ./zrepl/kazuki.m.mado.moe.crt;
    sopsKeyFile = ./zrepl/kazuki.m.mado.moe.key;
  };

  programs.virt-manager.enable = true;
  programs.steam.enable = true;
  virtualisation.spiceUSBRedirection.enable = true;

  my.services.aria2 = {
    package = pkgs.aria2-fast;
    maxConnectionPerServer = 128;
  };
  hardware.graphics.enable32Bit = true;

  my.services.tailscale = {
    enable = true;
    useRoutingFeatures = "client";
  };
  my.services.gateway = {
    enableIPv6 = true;
    enable = true;
    enableDocker = true;
    internalDomain = "${hostname}.m.mado.moe";
    lanOnlyIpRanges = [
      config.my.ip.ranges.local
      config.my.ip.ranges.lan
      config.my.ip.ranges.wireguard
      config.my.ip.ranges.tailscale
    ];
  };

  # Keep the previous inference server disabled.
  systemd.services.llama-qwen35.enable = false;

  systemd.services.strata = mkIf strataEnabled {
    description = "Strata API: Qwen3.6-35B-A3B Uncensored IQ4_XS";
    wantedBy = [ "multi-user.target" ];
    after = [ "network-online.target" ];
    wants = [ "network-online.target" ];
    environment.LD_LIBRARY_PATH = lib.makeLibraryPath [
      "/run/opengl-driver"
      pkgs.gcc.cc.lib
      pkgs.zlib
      pkgs.cudaPackages_13_0.cudatoolkit
    ];
    preStart = ''
      if [ ! -f "${strataModelFile}" ]; then
        echo "Strata model file missing: ${strataModelFile}" >&2
        exit 1
      fi
      if [ ! -f "${strataPack}/tokenizer/vocab.json" ]; then
        mkdir -p "${strataPack}"
        ${pkgs.strata}/bin/strata-tokenizer --gguf "${strataModelFile}" --out "${strataPack}"
      fi
    '';
    serviceConfig = {
      User = "sinkerine";
      Group = "users";
      WorkingDirectory = "${pkgs.strata}/share/strata";
      ExecStart = "${pkgs.strata}/bin/strata-server --engine strata --config ${strataConfig} --port 8081";
      LogsDirectory = "strata";
      LogsDirectoryMode = "0750";
      Restart = "on-failure";
      RestartSec = 5;
      TimeoutStartSec = "infinity";
      SupplementaryGroups = [
        "video"
        "render"
      ];
      LimitMEMLOCK = "infinity";
    };
  };

  services.comfyui = {
    enable = true;
    package = pkgsCuda.comfyui;
    listen = [ "127.0.0.1" ];
    port = 8188;
    extraArgs = [ "--disable-auto-launch" ];
  };

  systemd.services.comfyui.serviceConfig.EnvironmentFile =
    config.sops.templates."comfyui-seedance.env".path;

  services.traefik.dynamicConfigOptions.http = {
    routers.comfyui = {
      rule = "Host(`comfyui.${hostname}.m.mado.moe`)";
      entryPoints = [ "websecure" ];
      tls.certResolver = "default";
      middlewares = [ "lan-only@file" ];
      service = "comfyui";
    };
    services.comfyui.loadBalancer = {
      servers = [ { url = "http://127.0.0.1:8188"; } ];
      responseForwarding.flushInterval = "-1ms";
    };
    routers.strata = mkIf strataEnabled {
      rule = "Host(`strata.${hostname}.m.mado.moe`)";
      entryPoints = [ "websecure" ];
      tls.certResolver = "default";
      middlewares = [ "lan-only@file" ];
      service = "strata";
    };
    services.strata = mkIf strataEnabled {
      loadBalancer = {
        servers = [ { url = "http://127.0.0.1:8081"; } ];
        responseForwarding.flushInterval = "-1ms";
      };
    };
    routers.agent-artifacts = {
      rule = "Host(`artifacts.${hostname}.m.mado.moe`)";
      entryPoints = [ "websecure" ];
      tls.certResolver = "default";
      middlewares = [ "lan-only@file" ];
      service = "agent-artifacts";
    };
    services.agent-artifacts.loadBalancer = {
      servers = [ { url = "http://127.0.0.1:4317"; } ];
      responseForwarding.flushInterval = "-1ms";
    };
  };

  my.services.smartd.enable = true;
  my.services.metrics = {
    enable = true;
    enableScrapeSmartctl = true;
  };
}
