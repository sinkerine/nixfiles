{
  description = "Asako's proxy and Makina's profile exporter, usable without evaluating a whole system";

  # nixpkgs comes from the root flake.lock, so both always share store paths
  # and there is no second lock file to update.
  outputs = _:
    let
      system = "x86_64-linux";
      lock = builtins.fromJSON (builtins.readFile ../flake.lock);
      nixpkgs = builtins.fetchTree lock.nodes.${lock.nodes.root.inputs.nixpkgs}.locked;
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
