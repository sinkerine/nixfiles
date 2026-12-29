# Proxy flake

Asako's proxy and Makina's profile exporter, usable without evaluating or
rebuilding a whole system. It reads files from the rest of the repository but has
its own `flake.lock`. When the root nixpkgs changes, set the same revision here
(command in `flake.nix`) so Asako does not need a second nixpkgs.

| Package | Contents |
| --- | --- |
| `asako` | sing-box, rule sets, config templates, encrypted secrets and scripts for Asako's proxy units |
| `makina` | `makina-sing-box-android-profiles`, see [Makina](../hosts/makina/README.md) |

## Updating Asako

After pulling `/nixfiles` on Asako:

```sh
asako-proxy update
```

This builds the `asako` package, installs it into
`/nix/var/nix/profiles/asako-proxy` and restarts the proxy on the current
selection. It covers configs, scripts, SOPS secrets and the sing-box version.
New files must be tracked by Git.

Only changes to the units themselves, in `hosts/asako/proxy-options.nix`, need a
system switch. A switch installs the package only if the profile does not exist
yet, so it never replaces a newer one.

To go back to the previous version:

```sh
sudo nix-env -p /nix/var/nix/profiles/asako-proxy --rollback
asako-proxy michiru  # or the current selection, after `asako-proxy off`
```
