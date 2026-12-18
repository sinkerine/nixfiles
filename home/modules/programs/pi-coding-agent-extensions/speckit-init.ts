import { existsSync } from "node:fs";
import path from "node:path";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";

const SPECIFY_BIN_PLACEHOLDER = "@SPECIFY_BIN@";
const specifyBin = SPECIFY_BIN_PLACEHOLDER.startsWith("/") ? SPECIFY_BIN_PLACEHOLDER : "specify";
const ROLES_BIN_PLACEHOLDER = "@SPECKIT_ROLES_BIN@";
const rolesBin = ROLES_BIN_PLACEHOLDER.startsWith("/") ? ROLES_BIN_PLACEHOLDER : "speckit-roles-install";

export function parseArgs(raw: string): string[] {
  const args: string[] = [];
  let current = "";
  let quote: "'" | '"' | null = null;
  let escaping = false;

  for (const ch of raw) {
    if (escaping) {
      current += ch;
      escaping = false;
      continue;
    }
    if (ch === "\\" && quote !== "'") {
      escaping = true;
      continue;
    }
    if (quote) {
      if (ch === quote) quote = null;
      else current += ch;
      continue;
    }
    if (ch === "'" || ch === '"') {
      quote = ch;
      continue;
    }
    if (/\s/.test(ch)) {
      if (current.length > 0) {
        args.push(current);
        current = "";
      }
      continue;
    }
    current += ch;
  }
  if (escaping) current += "\\";
  if (current.length > 0) args.push(current);
  return args;
}

export default function speckitInit(pi: ExtensionAPI) {
  pi.registerCommand("speckit.init", {
    description: "Initialize Spec Kit in this workspace and reload /speckit.* commands",
    handler: async (rawArgs, ctx) => {
      const extraArgs = parseArgs(rawArgs ?? "");
      const hasSpecifyDir = existsSync(path.join(ctx.cwd, ".specify"));
      const argv =
        hasSpecifyDir && extraArgs.length === 0
          ? ["integration", "install", "pi"]
          : [
              "init",
              "--here",
              "--force",
              "--non-interactive",
              "--integration",
              "pi",
              "--script",
              "sh",
              ...extraArgs,
            ];

      const result = await pi.exec(specifyBin, argv, { cwd: ctx.cwd, timeout: 60_000 });
      if (result.code !== 0) {
        const detail = (result.stderr || result.stdout || "").trim().slice(0, 400);
        const suffix = detail ? `: ${detail}` : "";
        ctx.ui.notify(`Spec Kit init failed (exit ${result.code})${suffix}`, "error");
        return;
      }

      const roles = await pi.exec(rolesBin, [], { cwd: ctx.cwd, timeout: 60_000 });
      if (roles.code !== 0) {
        const detail = (roles.stderr || roles.stdout || "").trim().slice(0, 400);
        const suffix = detail ? `: ${detail}` : "";
        ctx.ui.notify(`Spec Kit e2e-roles preset install failed (exit ${roles.code})${suffix}`, "error");
        return;
      }

      ctx.ui.notify("Spec Kit initialized for Pi. Reloading /speckit.* commands.", "info");
      await ctx.reload();
      return;
    },
  });
}
