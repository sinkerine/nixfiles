{ config, lib, pkgs, ... }:

let
  cfg = config.my.services.regionalProxy;
  inherit (lib) mkIf;
  primaryTargets = builtins.fromJSON (builtins.readFile ../../../../common/reality-primary-targets.json);
  credentialDir = "/etc/regional-proxy/credentials";
  configPath = "/run/sing-box-hk-relay/config.json";
  # `mux` listeners serve multiplexed clients (few long-lived TLS sessions
  # instead of one per app connection); Vision cannot be combined with mux.
  publicRealityInbound = tag: listen: listen_port: mux: {
    type = "vless";
    inherit tag listen listen_port;
    users = map (user: user // lib.optionalAttrs (!mux) { flow = "xtls-rprx-vision"; }) [
      { name = "hk-direct"; uuid = "@HK_DIRECT_UUID@"; }
      { name = "us-exit"; uuid = "@US_EXIT_UUID@"; }
    ];
    tls = {
      enabled = true;
      server_name = primaryTargets.michiru;
      reality = {
        enabled = true;
        handshake = { server = primaryTargets.michiru; server_port = 443; };
        private_key = "@REALITY_PRIVATE_KEY@";
        short_id = "@REALITY_SHORT_ID@";
      };
    };
  } // lib.optionalAttrs mux { multiplex = { enabled = true; padding = true; }; };
  # Hotel networks in China cut off Michiru's IP seconds after a TLS or QUIC
  # handshake. Salamander obfuscation hides the QUIC handshake from them.
  hysteria2Inbound = {
    type = "hysteria2";
    tag = "public-hysteria2";
    listen = "::";
    listen_port = config.my.ports.hysteria2.listen;
    users = [
      { name = "hk-direct"; password = "@HY2_DIRECT_PASSWORD@"; }
      { name = "us-exit"; password = "@HY2_US_PASSWORD@"; }
    ];
    obfs = { type = "salamander"; password = "@HY2_OBFS_PASSWORD@"; };
    tls = {
      enabled = true;
      alpn = [ "h3" ];
      certificate_path = "${./hysteria2-cert.pem}";
      key_path = "${credentialDir}/hy2-tls-key";
    };
  };
  publicInbounds = [ "public-reality" "public-reality-legacy" "public-hysteria2" ];
  singBoxConfig = builtins.toJSON {
    log.level = "warn";
    inbounds = [
      (publicRealityInbound "public-reality" "::" 443 false)
      (publicRealityInbound "public-reality-legacy" "::" 10087 true)
      hysteria2Inbound
      {
        type = "socks";
        tag = "tailnet-socks";
        listen = "0.0.0.0";
        listen_port = 10088;
        bind_interface = "tailscale0";
        users = [ { username = "@TAILNET_SOCKS_USER@"; password = "@TAILNET_SOCKS_PASSWORD@"; } ];
      }
    ];
    outbounds = [
      { type = "direct"; tag = "hk-uplink"; }
      { type = "direct"; tag = "tailnet"; bind_interface = "tailscale0"; }
      {
        type = "socks";
        tag = "sachi-us-exit";
        server = "100.64.0.1";
        server_port = 1080;
        version = "5";
        username = "@SACHI_SOCKS_USER@";
        password = "@SACHI_SOCKS_PASSWORD@";
      }
    ];
    route = {
      rules = [
        { inbound = publicInbounds; auth_user = [ "hk-direct" ]; ip_cidr = [ "100.64.0.0/10" "fd7a:115c:a1e0::/48" ]; outbound = "tailnet"; }
        { inbound = publicInbounds; auth_user = [ "hk-direct" ]; outbound = "hk-uplink"; }
        { inbound = publicInbounds; auth_user = [ "us-exit" ]; outbound = "sachi-us-exit"; }
        { inbound = [ "tailnet-socks" ]; ip_cidr = [ "100.64.0.0/10" "fd7a:115c:a1e0::/48" ]; outbound = "tailnet"; }
        { inbound = [ "tailnet-socks" ]; outbound = "hk-uplink"; }
      ];
      final = "hk-uplink";
    };
  };
  templateFile = pkgs.writeText "sing-box-hk-relay-template.json" singBoxConfig;
  render = pkgs.writeShellScript "render-sing-box-hk-relay" ''
    install -d -m 0750 /run/sing-box-hk-relay
    ${pkgs.python3}/bin/python ${./render.py} ${templateFile} ${configPath} ${credentialDir}
    ${pkgs.sing-box}/bin/sing-box check -c ${configPath}
  '';
in
{
  imports = [ ../../../misc/ports.nix ];

  config = mkIf cfg.hkRelay {
    assertions = [
      {
        assertion = pkgs.sing-box.version == "1.14.4";
        message = "HK relay requires sing-box 1.14.4";
      }
    ];

    environment.systemPackages = [ pkgs.sing-box ];
    services.tailscale = {
      enable = true;
      useRoutingFeatures = "client";
      extraUpFlags = [ "--login-server=https://headscale.mado.moe" "--accept-dns=false" ];
      extraSetFlags = [ "--accept-dns=false" ];
    };
    users.users.sing-box = { isSystemUser = true; group = "sing-box"; };
    users.groups.sing-box = { };
    systemd.tmpfiles.rules = [ "d /run/sing-box-hk-relay 0750 sing-box sing-box - -" ];
    systemd.services.sing-box-hk-relay = {
      description = "Hong Kong VLESS Reality and Hysteria2 relay";
      wantedBy = [ "multi-user.target" ];
      after = [ "network-online.target" "tailscaled.service" ];
      wants = [ "network-online.target" "tailscaled.service" ];
      unitConfig.ConditionPathExists = "${credentialDir}/hk-direct-uuid";
      serviceConfig = {
        Type = "simple";
        User = "sing-box";
        Group = "sing-box";
        UMask = "0077";
        ExecStartPre = render;
        ExecStart = "${pkgs.sing-box}/bin/sing-box run -c ${configPath}";
        Restart = "on-failure";
        RestartSec = 5;
        NoNewPrivileges = true;
        AmbientCapabilities = [ "CAP_NET_BIND_SERVICE" ];
        CapabilityBoundingSet = [ "CAP_NET_BIND_SERVICE" ];
        ReadWritePaths = [ "/run/sing-box-hk-relay" ];
        ProtectSystem = "strict";
        ProtectHome = true;
        PrivateTmp = true;
      };
    };
    networking.firewall.allowedTCPPorts = [ 443 10087 ];
    networking.firewall.allowedUDPPorts = [ config.my.ports.hysteria2.listen ];
    networking.firewall.interfaces.tailscale0.allowedTCPPorts = [ 10088 ];
  };
}
