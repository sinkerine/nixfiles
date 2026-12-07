import assert from "node:assert/strict";
import test from "node:test";
import { pathToFileURL } from "node:url";

const extPath = process.env.E2E_FEATURE_ROUTING_EXTENSION
  ? pathToFileURL(process.env.E2E_FEATURE_ROUTING_EXTENSION).href
  : new URL("./e2e-feature-routing.ts", import.meta.url).href;
const { default: routing } = await import(extPath);

const skillMessage = { type: "message", message: { role: "user", content: [{ type: "text", text: '<skill name="e2e-feature" location="/x">' }] } };

function setup({ model, invoked, setModelResult = true }) {
  const handlers = new Map();
  const state = { model, thinking: "high", notes: [] };
  routing({
    on: (name, fn) => handlers.set(name, fn),
    setModel: async (m) => { if (setModelResult) state.model = m; return setModelResult; },
    getThinkingLevel: () => state.thinking,
    setThinkingLevel: (level) => { state.thinking = level; },
  });
  const ctx = {
    get model() { return state.model; },
    sessionManager: { getBranch: () => (invoked ? [skillMessage] : []) },
    modelRegistry: { find: (provider, id) => ({ provider, id }) },
    ui: { notify: (msg, level) => state.notes.push({ msg, level }) },
  };
  return { input: (text) => handlers.get("input")({ text }, ctx), state };
}

const gemini = { provider: "magpie", id: "group/gemini" };

test("restores Opus when a host resumes a running orchestrator on another model", async () => {
  const { input, state } = setup({ model: gemini, invoked: true });
  assert.equal(await input("PLAN_READY docs/features/x-plan.md"), undefined);
  assert.deepEqual(state.model, { provider: "magpie", id: "group/opus" });
  assert.equal(state.thinking, "medium");
});

test("keeps a quota fallback to Sol during a run", async () => {
  const sol = { provider: "magpie", id: "group/sol" };
  const { input, state } = setup({ model: sol, invoked: true });
  await input("continue");
  assert.equal(state.model, sol);
  assert.equal(state.thinking, "medium");
});

test("ignores ordinary sessions", async () => {
  const { input, state } = setup({ model: gemini, invoked: false });
  await input("hello");
  assert.equal(state.model, gemini);
  assert.equal(state.thinking, "high");
});

test("blocks a new invocation but never drops a message to a running orchestrator when Opus is unavailable", async () => {
  const fresh = setup({ model: gemini, invoked: false, setModelResult: false });
  assert.deepEqual(await fresh.input("/skill:e2e-feature add x"), { action: "handled" });
  const running = setup({ model: gemini, invoked: true, setModelResult: false });
  assert.equal(await running.input("PLAN_READY"), undefined);
  assert.equal(running.state.notes.at(-1).level, "error");
});
