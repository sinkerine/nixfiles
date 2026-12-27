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
    rev = "1f3f75a7770a99d4be9cfd5e87c485340a6e7e77";
    hash = "sha256-fLCl4ZpSpXZd9AYYXr4q+wJn4R1WlnkGMs8dBXssig8=";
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
