{ lib, fetchFromGitHub, stdenvNoCC }:

stdenvNoCC.mkDerivation {
  pname = "pi-hindsight";
  version = "0.1.0-unstable-2026-12-27";

  src = fetchFromGitHub {
    owner = "sinkerine";
    repo = "pi-hindsight";
    rev = "8fc1aee3dab7025564b4504296707bc3c6d9d5fd";
    hash = "sha256-NGEMkvOxV1VG8JYIJcQ+zBUfgULzs3UYtqQ9dWM2450=";
  };

  dontConfigure = true;
  dontBuild = true;

  installPhase = ''
    runHook preInstall
    mkdir -p $out/lib/node_modules/pi-hindsight-memory
    cp -r -- src package.json README.md $out/lib/node_modules/pi-hindsight-memory/
    runHook postInstall
  '';

  meta = {
    description = "Long-term Hindsight memory extension for Pi";
    homepage = "https://github.com/sinkerine/pi-hindsight";
    platforms = lib.platforms.all;
  };
}
