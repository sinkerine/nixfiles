# Nixfiles invariants

Draft — existing project rules and integration constraints.

## ARCH-001 — Installation ownership

Nix owns software installation. Prefer Home Manager for eligible user tools;
system services belong to the host configuration. Check the owning output in
[flake.nix](../../flake.nix) and follow [host verification rules](../../AGENTS.md).
A system build alone is not evidence of user profile activation.

## ARCH-002 — Writable project state

The Pi installer owns staging; Specify owns project prompt composition. Do not
mutate the store or install read-only preset sources as editable project state.
Check add and update in a disposable checkout, verify generated commands load
and inspect project-specific differences before refreshing a live checkout.
Extension tests alone do not verify generated prompts.
