{
  description = "Asako's proxy and Makina's profile exporter, usable without evaluating a whole system";

  # Keep the lock on the root flake's nixpkgs so both share store paths:
  #   nix flake update --flake /nixfiles/proxy --override-input nixpkgs github:nixos/nixpkgs/<rev>
  inputs.nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";

  outputs = { nixpkgs, ... }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
      asako = pkgs.callPackage ./asako.nix { };
      makina = pkgs.callPackage ./makina.nix { };
    in
    {
      packages.${system} = {
        inherit asako makina;
        default = asako;
      };
    };
}
