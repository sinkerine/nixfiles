import assert from "node:assert/strict";
import { mkdtempSync, mkdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import test from "node:test";
import { pathToFileURL } from "node:url";

const extPath = process.env.SPECKIT_INIT_EXTENSION
  ? pathToFileURL(process.env.SPECKIT_INIT_EXTENSION).href
  : new URL("./speckit-init.ts", import.meta.url).href;
const { default: speckitInit, parseArgs } = await import(extPath);

const ok = { code: 0, stdout: "", stderr: "" };

function setup({ cwd, execResult = ok, rolesResult = ok }) {
  const commands = new Map();
  const calls = [];
  const notes = [];
  let reloaded = 0;

  speckitInit({
    registerCommand: (name, def) => commands.set(name, def),
    exec: async (bin, args, opts) => {
      calls.push({ bin, args, opts });
      return bin.endsWith("speckit-roles-install") ? rolesResult : execResult;
    },
  });

  const ctx = {
    cwd,
    ui: { notify: (msg, level) => notes.push({ msg, level }) },
    reload: async () => {
      reloaded += 1;
    },
  };

  return {
    run: (args = "") => commands.get("speckit.init").handler(args, ctx),
    calls,
    notes,
    get reloaded() {
      return reloaded;
    },
  };
}

test("parseArgs splits whitespace and preserves quoted values", () => {
  assert.deepEqual(
    parseArgs('--preset lean --integration-options="--foo bar" \'baz qux\''),
    ["--preset", "lean", "--integration-options=--foo bar", "baz qux"],
  );
});

test("initializes a fresh workspace and reloads Pi", async () => {
  const cwd = mkdtempSync(path.join(tmpdir(), "speckit-init-fresh-"));
  try {
    const h = setup({ cwd });
    await h.run("");
    assert.equal(h.calls.length, 2);
    assert.match(h.calls[1].bin, /speckit-roles-install$/);
    assert.equal(h.calls[1].opts.cwd, cwd);
    assert.deepEqual(h.calls[0].args, [
      "init",
      "--here",
      "--force",
      "--non-interactive",
      "--integration",
      "pi",
      "--script",
      "sh",
    ]);
    assert.equal(h.calls[0].opts.cwd, cwd);
    assert.equal(h.reloaded, 1);
    assert.equal(h.notes.at(-1).level, "info");
  } finally {
    rmSync(cwd, { recursive: true, force: true });
  }
});

test("installs pi integration without clobbering when .specify already exists", async () => {
  const cwd = mkdtempSync(path.join(tmpdir(), "speckit-init-existing-"));
  try {
    mkdirSync(path.join(cwd, ".specify"));
    const h = setup({ cwd });
    await h.run("");
    assert.deepEqual(h.calls[0].args, ["integration", "install", "pi"]);
    assert.equal(h.reloaded, 1);
  } finally {
    rmSync(cwd, { recursive: true, force: true });
  }
});

test("forwards extra arguments to specify init", async () => {
  const cwd = mkdtempSync(path.join(tmpdir(), "speckit-init-args-"));
  try {
    mkdirSync(path.join(cwd, ".specify"));
    const h = setup({ cwd });
    await h.run("--preset lean --extension git");
    assert.deepEqual(h.calls[0].args, [
      "init",
      "--here",
      "--force",
      "--non-interactive",
      "--integration",
      "pi",
      "--script",
      "sh",
      "--preset",
      "lean",
      "--extension",
      "git",
    ]);
    assert.equal(h.reloaded, 1);
  } finally {
    rmSync(cwd, { recursive: true, force: true });
  }
});

test("reports errors and skips reload on non-zero exit", async () => {
  const cwd = mkdtempSync(path.join(tmpdir(), "speckit-init-fail-"));
  try {
    const h = setup({
      cwd,
      execResult: { code: 2, stdout: "", stderr: "invalid option" },
    });
    await h.run("--bad-flag");
    assert.equal(h.calls.length, 1);
    assert.equal(h.reloaded, 0);
    assert.equal(h.notes.at(-1).level, "error");
    assert.match(h.notes.at(-1).msg, /exit 2.*invalid option/);
  } finally {
    rmSync(cwd, { recursive: true, force: true });
  }
});

test("reports a failed preset install and skips reload", async () => {
  const cwd = mkdtempSync(path.join(tmpdir(), "speckit-init-roles-fail-"));
  try {
    const h = setup({ cwd, rolesResult: { code: 1, stdout: "", stderr: "bad preset" } });
    await h.run("");
    assert.equal(h.reloaded, 0);
    assert.equal(h.notes.at(-1).level, "error");
    assert.match(h.notes.at(-1).msg, /e2e-roles.*exit 1.*bad preset/);
  } finally {
    rmSync(cwd, { recursive: true, force: true });
  }
});
