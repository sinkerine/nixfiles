{ pkgs, ... }:

{
  # Runs the exporter from the proxy flake, so profile changes need no switch.
  environment.systemPackages = [
    (pkgs.writeShellScriptBin "makina-sing-box-android-profiles" ''
      exec nix run 'git+file:///nixfiles?dir=proxy#makina' -- "$@"
    '')
  ];
}
