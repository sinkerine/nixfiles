{
  buildNpmPackage,
  fetchFromGitHub,
  lib,
  jq,
}:

buildNpmPackage {
  pname = "better-paseo";
  version = "1.10.1";

  src = fetchFromGitHub {
    owner = "sinkerine";
    repo = "better-paseo";
    rev = "6cd5844093e9ad254d976d0d779312b302da240c";
    hash = "sha256-uuVw7L1oqvpTirtCwp40LbXWHf/v2615ki9KKsUIUdU=";
  };

  npmDepsHash = "sha256-pp46HAPIUGxT4es/JyIMAWlQ6tQYoOGSQQm93EA6LDs=";
  npmFlags = [ "--ignore-scripts" ];
  npmBuildScript = "build:client";
  npmBuildFlags = [
    "--"
    "--install"
    "--force"
  ];
  nativeBuildInputs = [ jq ];

  installPhase = ''
    runHook preInstall
    mkdir -p "$out"
    cp -r index.client.ts index.server.ts client server shared assets node_modules package.json OVERVIEW.md "$out/"
    # Nix supplies dependencies and the client bundle; no runtime preparation is needed.
    jq 'del(.build)' paseo-plugin.json > "$out/paseo-plugin.json"
    runHook postInstall
  '';

  meta = {
    description = "Task board and enhanced chat timeline for Paseo";
    homepage = "https://github.com/sinkerine/better-paseo";
    license = lib.licenses.mit;
    platforms = lib.platforms.unix;
  };
}
