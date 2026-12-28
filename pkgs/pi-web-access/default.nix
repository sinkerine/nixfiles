{
  buildNpmPackage,
  fetchFromGitHub,
}:

buildNpmPackage {
  pname = "pi-web-access";
  version = "0.49.0";

  src = fetchFromGitHub {
    owner = "nicobailon";
    repo = "pi-web-access";
    rev = "v0.49.0";
    hash = "sha256-9ObBLnQFzfvq/3s27RGeW+VXwaK5x5Sz9wI8ihLWpRw=";
  };

  npmDepsHash = "sha256-mM4IjU8aeIQOyGwvG0T5rhvCFo+XhjQ4tfScnAYZLg4=";
  npmFlags = [ "--omit=dev" ];
  dontNpmBuild = true;

  meta = {
    description = "Web access extension for Pi coding agent";
    homepage = "https://github.com/nicobailon/pi-web-access";
  };
}
