import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const root = new URL("../../", import.meta.url);
const source = readFileSync(new URL("extension/engine.js", root), "utf8");
const BASE = "https://github.com/legitbizXYZ/doxxx/releases/latest/download/";

// The extension's scripts are plain globals, so read them out of a fresh context.
const names =
  "ENGINE_VERSION, engineDownload, engineOutdated, engineProblem, pingEngine, waitForEngine";
function load(globals = {}) {
  const context = vm.createContext({ HOST: "com.doxxx.bridge", crypto, console, ...globals });
  return vm.runInContext(`${source}\n;({ ${names} })`, context);
}
const engine = load();

test("the extension expects the engine in this repository", () => {
  const { version } = JSON.parse(readFileSync(new URL("doxxx/version.json", root), "utf8"));
  assert.equal(engine.ENGINE_VERSION, version);
});

test("the download matches the computer", () => {
  const url = (os, arch) => engine.engineDownload({ os, arch })?.url;
  assert.equal(url("mac", "arm64"), `${BASE}doxxx-mac-arm64.pkg`);
  assert.equal(url("mac", "x86-64"), `${BASE}doxxx-mac-x64.pkg`);
  assert.equal(url("win", "x86-64"), `${BASE}doxxx-windows-x64.exe`);
  assert.equal(url("win", "arm64"), `${BASE}doxxx-windows-x64.exe`);
  // 32-bit Chrome reports its own type, even on a 64-bit PC.
  assert.equal(url("win", "x86-32"), `${BASE}doxxx-windows-x64.exe`);
  assert.equal(url("linux", "x86-64"), undefined);
});

test("versions compare number by number", () => {
  assert.equal(engine.engineOutdated("1.9.0.0", "1.10.0.0"), true);
  assert.equal(engine.engineOutdated("1.10.0.0", "1.9.0.0"), false);
  assert.equal(engine.engineOutdated("1.9", "1.9.0.0"), false);
});

test("an unreadable version is never called outdated", () => {
  for (const bad of ["N/A", "", undefined, "1.x", "error_report_via_gh_issues"]) {
    assert.equal(engine.engineOutdated(bad, "1.9.0.0"), false, String(bad));
  }
});

test("Chrome's errors map to what the user can do", () => {
  const is = (text, problem) => assert.equal(engine.engineProblem(text), problem);
  is("Specified native messaging host not found.", "missing");
  is("Access to the specified native messaging host is forbidden.", "forbidden");
  is("Failed to start native messaging host.", "broken");
  is("Native host has exited.", "broken");
  is("", "broken");
});

function fakePort() {
  const listeners = { message: [], disconnect: [] };
  return {
    listeners,
    sent: [],
    closed: false,
    onMessage: { addListener: (f) => listeners.message.push(f) },
    onDisconnect: { addListener: (f) => listeners.disconnect.push(f) },
    postMessage(message) { this.sent.push(message); },
    disconnect() { this.closed = true; },
  };
}

test("a ping resolves with the pong and closes the port", async () => {
  const port = fakePort();
  const { pingEngine } = load({ chrome: { runtime: { connectNative: () => port } } });
  const reply = pingEngine();
  assert.equal(port.sent[0].action, "ping");
  port.listeners.message[0]({ type: "pong", version: "1.9.0.0" });
  assert.equal((await reply).version, "1.9.0.0");
  assert.equal(port.closed, true);
});

test("a ping rejects with Chrome's reason", async () => {
  const port = fakePort();
  const runtime = { connectNative: () => port, lastError: { message: "Native host has exited." } };
  const reply = load({ chrome: { runtime } }).pingEngine();
  port.listeners.disconnect[0]();
  await assert.rejects(reply, /Native host has exited/);
});

function setup(hidden = false, options = {}) {
  const timers = new Map();
  let next = 1;
  const doc = {
    hidden,
    listeners: new Set(),
    addEventListener(_, f) { this.listeners.add(f); },
    removeEventListener(_, f) { this.listeners.delete(f); },
    show(visible) { this.hidden = !visible; for (const f of [...this.listeners]) f(); },
  };
  const { waitForEngine } = load({
    setTimeout: (f, ms) => { timers.set(next, { f, ms }); return next++; },
    clearTimeout: (id) => timers.delete(id),
  });
  const pings = [];
  const ping = () => new Promise((resolve, reject) => pings.push({ resolve, reject }));
  const ready = [];
  const stop = waitForEngine((pong) => ready.push(pong), { ping, doc, ...options });
  const settle = () => new Promise((resolve) => setImmediate(resolve));
  const tick = () => { for (const [id, t] of [...timers]) { timers.delete(id); t.f(); } };
  return { doc, pings, ready, stop, settle, tick, timers };
}

test("waiting pings every 3 seconds until the engine answers, once", async () => {
  const w = setup();
  assert.equal(w.pings.length, 1);
  w.tick();
  assert.equal(w.pings.length, 1, "no second ping while one is open");
  w.pings[0].reject(new Error("not found"));
  await w.settle();
  assert.deepEqual([...w.timers.values()].map((t) => t.ms), [3000]);
  w.tick();
  assert.equal(w.pings.length, 2);
  w.doc.show(true);
  assert.equal(w.pings.length, 2, "a visibility change never overlaps a ping");
  w.pings[1].resolve({ version: "1.9.0.0" });
  await w.settle();
  w.doc.show(true);
  w.tick();
  assert.equal(w.ready.length, 1);
  assert.equal(w.pings.length, 2);
});

test("a hidden page doesn't ping, and checks at once when shown", async () => {
  const w = setup(true);
  assert.equal(w.pings.length, 0);
  w.doc.show(true);
  assert.equal(w.pings.length, 1);
  w.pings[0].reject(new Error("not found"));
  await w.settle();
  w.doc.show(false);
  w.tick();
  assert.equal(w.pings.length, 1);
  w.doc.show(true);
  assert.equal(w.pings.length, 2);
});

test("stopping ignores a reply that arrives later", async () => {
  const w = setup();
  w.stop();
  w.pings[0].resolve({ version: "1.9.0.0" });
  await w.settle();
  w.doc.show(true);
  w.tick();
  assert.equal(w.ready.length, 0);
  assert.equal(w.pings.length, 1);
});

test("each failed check reports its reason, so the card can change", async () => {
  const reasons = [];
  const w = setup(false, { onFailure: (message) => reasons.push(message) });
  w.pings[0].reject(new Error("Specified native messaging host not found."));
  await w.settle();
  w.tick();
  w.pings[1].reject(new Error("Native host has exited."));
  await w.settle();
  assert.deepEqual(reasons, [
    "Specified native messaging host not found.",
    "Native host has exited.",
  ]);
  w.tick();
  w.stop();
  w.pings[2].reject(new Error("late"));
  await w.settle();
  assert.equal(reasons.length, 2);
});
