# Nixfiles architecture

Draft map of existing wiring; not an independent review or a deployment inventory.
See [system constraints](invariants.md).

- [flake.nix](../../flake.nix) composes inputs and [overlays](../../overlays/)
  into package sets. Host configuration produces NixOS systems; user/host arguments
  produce separate Home Manager configurations. Deployment targets select these
  outputs. A successful build does not change the active generation.
- [Home modules](../../home/modules/) own user programs. The
  [Pi module](../../home/modules/programs/pi-coding-agent.nix) wires packaged tools,
  extension checks, Python environment and the Spec Kit installer.
- [Spec Kit init](../../home/modules/programs/pi-coding-agent-extensions/speckit-init.ts)
  invokes setup and preset installation. The installer stages a writable copy of
  [e2e-roles](../../home/modules/programs/spec-kit-presets/e2e-roles/) and calls
  Specify to compose project prompts. Each checkout owns its installed snapshot.
  Refresh deliberately after checking local changes; reload Pi after installation.

For changes involving shared boundaries, assess affected hosts, outputs, activation
and downstream projects. Use /speckit.architecture check to compare this map with
current wiring. Do not infer remote deployment state from repository contents.
