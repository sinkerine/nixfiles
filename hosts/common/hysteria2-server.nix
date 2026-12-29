# Obfuscated Hysteria2 listener for Asako and Makina, added to a host's
# sing-box-server.json with `inbound`.
{ config, lib, ... }:

{
  options.my.hysteria2Server.inbound = lib.mkOption {
    type = lib.types.attrs;
    readOnly = true;
    description = "sing-box Hysteria2 inbound with SOPS placeholders.";
  };

  config = {
    my.hysteria2Server.inbound = {
      type = "hysteria2";
      tag = "hysteria2";
      listen = "::";
      listen_port = config.my.ports.hysteria2.listen;
      users = [
        { name = "asako"; password = config.sops.placeholder.hy2AsakoPassword; }
        { name = "makina"; password = config.sops.placeholder.hy2MakinaPassword; }
      ];
      obfs = { type = "salamander"; password = config.sops.placeholder.hy2ObfsPassword; };
      # Asako reaches Sachi over Tailscale, whose MTU is 1280. QUIC packets are
      # sent unfragmented, so larger ones are dropped there.
      initial_packet_size = 1200;
      disable_path_mtu_discovery = true;
      tls = {
        enabled = true;
        alpn = [ "h3" ];
        certificate_path = "${./hysteria2-cert.pem}";
        key_path = config.sops.secrets.hy2TLSKey.path;
      };
    };

    sops.secrets = lib.genAttrs [ "hy2AsakoPassword" "hy2MakinaPassword" "hy2ObfsPassword" "hy2TLSKey" ] (_: {
      sopsFile = ../makina/secrets.yaml;
      owner = "sing-box";
      group = "sing-box";
    });

    networking.firewall.allowedUDPPorts = [ config.my.ports.hysteria2.listen ];
  };
}
