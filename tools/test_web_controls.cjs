#!/usr/bin/env node
// Deterministic UI/worker controls and session tests; no ROM, real browser or WASM required.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

function events(target = {}) {
  const listeners = {};
  target.addEventListener = (type, cb) => (listeners[type] ||= []).push(cb);
  target.emit = (type, event = {}) => {
    event.preventDefault ||= () => {};
    return (listeners[type] || []).map(cb => cb(event));
  };
  return target;
}

async function testFrontend() {
  const elements = new Map();
  const document = events({hidden: false});
  function element(selector) {
    if (!elements.has(selector)) {
      const el = events({
        textContent: "", value: "0", checked: false, disabled: false, hidden: false,
        style: {}, classList: {toggle() {}}, replaceChildren() {}, setPointerCapture() {},
        getContext: () => ({putImageData() {}}),
      });
      el.focus = () => { document.activeElement = el; };
      elements.set(selector, el);
    }
    return elements.get(selector);
  }
  const attack = element("touch-attack");
  attack.dataset = {mask: "1"};
  document.querySelector = element;
  document.querySelectorAll = () => [attack];
  document.createElement = () => element("option");
  document.body = element("body");
  document.activeElement = document.body;
  const window = events();
  const messages = [];
  let worker;
  class FakeWorker {
    constructor() { worker = this; }
    postMessage(message) { messages.push(message); }
    terminate() { this.terminated = true; }
  }
  const navigator = {getGamepads: () => []};
  let poll;
  const context = {
    Worker: FakeWorker, document, window, navigator,
    fetch: async () => ({ok: true, json: async () => [{id: "test", label: "Test replay"}]}),
    setInterval: fn => { poll = fn; }, console, ImageData: class {},
  };
  vm.runInNewContext(fs.readFileSync("web/app.js", "utf8"), context);
  await new Promise(resolve => setImmediate(resolve));
  worker.onmessage({data: {type: "ready", message: "ready"}});
  worker.onmessage({data: {type: "mode", mode: "live", note: "playing"}});
  element("#screen").focus();
  navigator.getGamepads = () => { throw Error("Gamepad API blocked by permissions policy"); };
  window.emit("keydown", {code: "KeyZ"});
  window.emit("keyup", {code: "KeyZ"});
  assert.deepEqual(messages.slice(-2).map(x => x.pads[0]), [1, 0], "keyboard taps must work when the Gamepad API is blocked");
  attack.emit("pointerdown", {pointerId: 99});
  attack.emit("pointerup", {pointerId: 99});
  assert.deepEqual(messages.slice(-2).map(x => x.pads[0]), [1, 0], "touch taps must work when the Gamepad API is blocked");
  poll(); // periodic polling must also survive a blocked API
  const pad = (index, button) => ({index, connected: true, mapping: "standard",
    buttons: Array.from({length: 10}, (_, i) => ({pressed: i === button})), axes: [0, 0]});
  navigator.getGamepads = () => [pad(0, 0)];
  poll();
  assert.equal(messages.at(-1).pads[0], 2, "gamepad access can recover on a later poll");
  navigator.getGamepads = () => [pad(0, 2), pad(1, 0)];
  poll();
  assert.deepEqual(Array.from(messages.at(-1).pads), [1, 2, 0, 0]);
  navigator.getGamepads = () => [null, pad(1, 0)];
  poll();
  assert.deepEqual(Array.from(messages.at(-1).pads), [0, 2, 0, 0], "disconnecting P1 must not move P2 to P1");
  navigator.getGamepads = () => [null, pad(1, 0), pad(2, 3)];
  poll();
  assert.deepEqual(Array.from(messages.at(-1).pads), [4, 2, 0, 0], "a new gamepad takes the lowest vacant slot");
  navigator.getGamepads = () => { throw Error("temporarily blocked"); };
  poll();
  navigator.getGamepads = () => [null, pad(1, 0), pad(2, 3)];
  poll();
  assert.deepEqual(Array.from(messages.at(-1).pads), [4, 2, 0, 0], "temporary API failure must not shuffle players");
  navigator.getGamepads = () => [null, pad(1, 0), pad(2, 3), pad(3, 2), pad(4, 0), pad(5, 3)];
  poll();
  assert.deepEqual(Array.from(messages.at(-1).pads), [4, 2, 1, 2], "only four controllers can be assigned");
  navigator.getGamepads = () => [null, pad(1, 0), null, pad(3, 2), pad(4, 0), pad(5, 3)];
  poll();
  assert.deepEqual(Array.from(messages.at(-1).pads), [4, 2, 1, 2], "waiting fifth controller fills the vacancy without shifting others");
  // Distinguishable buttons confirm the waiting controller got the vacancy.
  navigator.getGamepads = () => [null, pad(1, 0), null, pad(3, 2), pad(4, 0), pad(5, 2)];
  poll();
  assert.deepEqual(Array.from(messages.at(-1).pads), [1, 2, 1, 2]);
  navigator.getGamepads = () => [null, pad(1, 8), null, pad(3, 8), pad(4, 8), pad(5, 8)];
  poll();
  assert.deepEqual(Array.from(messages.at(-1).pads), [512, 512, 0, 0], "coin follows the assigned player, not the device index");
  navigator.getGamepads = () => [];
  poll();
  element("#boot").onclick();
  assert.equal(element("#pause").disabled, true, "session controls are disabled while a new game starts");
  assert.equal(element("#take").disabled, true);
  worker.onmessage({data: {type: "mode", mode: "replay", note: "playing"}});
  worker.onmessage({data: {type: "progress", position: 4, total: 4}});
  assert.equal(element("#pause").disabled, true, "pause is disabled while the final checkpoint is being verified");
  assert.equal(element("#take").disabled, false);
  worker.onmessage({data: {type: "complete", message: "verified"}});
  assert.equal(element("#pause").disabled, true, "completed replay cannot be resumed");
  assert.equal(element("#take").disabled, false, "completed replay can still be taken over");
  worker.onmessage({data: {type: "error", message: "replay failed"}});
  assert.equal(element("#pause").disabled, true, "failed sessions cannot be resumed");
  assert.equal(element("#take").disabled, true, "failed sessions cannot be taken over");

  worker.onmessage({data: {type: "mode", mode: "replay", note: "playing"}});
  const oldSession = messages.findLast(m => m.type === "boot").sessionId;
  element("#take").onclick();
  const newSession = messages.findLast(m => m.type === "take-control").sessionId;
  assert.equal(element("#take").disabled, true, "takeover controls stay disabled until the new session starts");
  worker.onmessage({data: {type: "mode", sessionId: oldSession, mode: "replay", note: "stale mode"}});
  assert.equal(element("#pause").disabled, true, "old mode must not enable controls while takeover starts");
  worker.onmessage({data: {type: "mode", sessionId: newSession, mode: "live", note: "live takeover"}});
  for (const data of [
    {type: "complete", message: "stale verification"},
    {type: "error", message: "stale failure"},
    {type: "status", message: "stale status"},
    {type: "mode", mode: "replay", note: "stale mode"},
    {type: "progress", position: 4, total: 4},
    {type: "frame"}, // missing pixels would throw if the stale frame were drawn
  ]) worker.onmessage({data: {...data, sessionId: oldSession}});
  assert.equal(element("#pause").disabled, false, "stale replay messages must not disable pause after takeover");
  assert.equal(element("#take").disabled, true);
  assert.equal(element("#status-text").textContent, "live takeover");
  assert.notEqual(newSession, oldSession, "takeover starts a distinct message session");
  element("#boot").onclick();
  const bootSession = messages.findLast(m => m.type === "boot").sessionId;
  worker.onmessage({data: {type: "error", sessionId: newSession, message: "old failure"}});
  assert.notEqual(element("#status-text").textContent, "old failure", "stale errors must not overwrite a newer boot");
  worker.onmessage({data: {type: "mode", sessionId: bootSession, mode: "live", note: "playing"}});
  element("#replay").value = "test";
  element("#watch").onclick();
  const replaySession = messages.findLast(m => m.type === "load-replay").sessionId;
  assert.notEqual(replaySession, bootSession, "loading a replay starts a distinct message session");
  worker.onmessage({data: {type: "frame", sessionId: bootSession}});
  worker.onmessage({data: {type: "mode", sessionId: bootSession, mode: "live", note: "old game"}});
  assert.equal(element("#pause").disabled, true, "old game messages cannot reactivate controls during replay loading");
  worker.onmessage({data: {type: "mode", sessionId: replaySession, mode: "replay", note: "playing"}});
  element("#screen").focus();
  element("#player").value = "1";
  window.emit("keydown", {code: "KeyC"});
  window.emit("keyup", {code: "KeyC"});
  assert.deepEqual(messages.slice(-2).map(x => x.pads[1]), [4, 0], "taps follow the selected player");
  element("#player").value = "2";
  window.emit("keydown", {code: "Digit5"});
  assert.equal(messages.at(-1).pads[2] & 512, 0, "P3 cannot send a coin bit");
  window.emit("keyup", {code: "Digit5"});
  element("#player").value = "0";
  attack.emit("pointerdown", {pointerId: 1});
  attack.emit("pointerdown", {pointerId: 2});
  attack.emit("pointerup", {pointerId: 1});
  assert.equal(messages.at(-1).pads[0], 1, "one remaining finger keeps the button held");
  attack.emit("pointerup", {pointerId: 2});
  assert.deepEqual(messages.slice(-2).map(x => x.pads[0]), [1, 0], "short touch tap must send both edges immediately");
  window.emit("keydown", {code: "KeyX"});
  window.emit("blur");
  assert.equal(messages.at(-1).pads[0], 0);
  assert.equal(messages.at(-1).cancelPending, true);
  window.emit("keydown", {code: "KeyX"});
  document.hidden = true;
  document.emit("visibilitychange");
  assert.equal(messages.at(-1).pads[0], 0);
  assert.equal(messages.at(-1).cancelPending, true);

  let resolveOld;
  const rom = element("#rom");
  rom.files = [{name: "old.zip", size: 1, arrayBuffer: () => new Promise(resolve => { resolveOld = resolve; })}];
  const first = rom.emit("change")[0];
  const newerBuffer = new ArrayBuffer(2);
  rom.files = [{name: "new.zip", size: 2, arrayBuffer: async () => newerBuffer}];
  await rom.emit("change")[0];
  resolveOld(new ArrayBuffer(1));
  await first;
  const requests = messages.filter(x => x.type === "load-rom");
  assert.equal(requests.length, 1, "older file reads must not replace the latest ROM selection");
  assert.equal(requests[0].buffer, newerBuffer);
  assert.equal(messages.filter(x => x.type === "pause").length, 2, "each selection cancels pending worker activity");
  worker.onmessage({data: {type: "ready", romSelection: requests[0].romSelection - 1, message: "old ROM"}});
  assert.equal(element("#boot").disabled, true, "stale ready messages must not enable controls");
  worker.onmessage({data: {type: "ready", romSelection: requests[0].romSelection, message: "new ROM"}});
  assert.equal(element("#boot").disabled, false, "current ready message enables controls");

  let rejectOld;
  rom.files = [{name: "bad-old.zip", size: 1, arrayBuffer: () => new Promise((_, reject) => { rejectOld = reject; })}];
  const failed = rom.emit("change")[0];
  rom.files = [{name: "latest.zip", size: 2, arrayBuffer: async () => new ArrayBuffer(2)}];
  await rom.emit("change")[0];
  element("#status-text").textContent = "latest selection";
  rejectOld(Error("obsolete read failed"));
  await failed;
  assert.equal(element("#status-text").textContent, "latest selection", "obsolete read errors must not overwrite current status");

  let resolveBeforeOversize;
  rom.files = [{name: "pending.zip", size: 1, arrayBuffer: () => new Promise(resolve => { resolveBeforeOversize = resolve; })}];
  const pending = rom.emit("change")[0];
  rom.files = [{name: "oversize.zip", size: 100 * 1024 * 1024 + 1}];
  await rom.emit("change")[0];
  const loadsBefore = messages.filter(x => x.type === "load-rom").length;
  resolveBeforeOversize(new ArrayBuffer(1));
  await pending;
  assert.equal(messages.filter(x => x.type === "load-rom").length, loadsBefore, "an invalid newer selection still cancels older reads");
  assert.match(element("#status-text").textContent, /exceeds 100 MB/);

  // An uncaught worker error leaves no functioning runtime to receive requests.
  let resolveCrashedRead;
  rom.files = [{name: "crashed.zip", size: 1, arrayBuffer: () => new Promise(resolve => { resolveCrashedRead = resolve; })}];
  const crashingRead = rom.emit("change")[0];
  worker.onerror({message: "worker initialization failed"});
  assert.equal(rom.disabled, true, "worker failure disables further ROM loads until reload");
  assert.equal(worker.terminated, true);
  assert.equal(element("#boot").disabled, true);
  assert.match(element("#status-text").textContent, /reload/i);
  const beforeRead = messages.filter(m => m.type === "load-rom").length;
  worker.onmessage({data: {type: "ready", message: "late ready"}});
  assert.equal(element("#boot").disabled, true, "queued worker messages cannot revive a failed worker");
  resolveCrashedRead(new ArrayBuffer(1));
  await crashingRead;
  assert.equal(messages.filter(m => m.type === "load-rom").length, beforeRead, "a file read pending at worker failure cannot start a load");
  assert.match(element("#status-text").textContent, /reload/i);
}

async function testWorker() {
  const steps = [], messages = [], timers = new Map();
  let timerId = 0, frame = 0, rejectFetch, rejectRom, failBoot = false, failStep = false;
  const fake = {
    FS: {mkdir() {}, analyzePath: () => ({exists: true}), writeFile() {}},
    _ga2_init: () => {frame = 0; return 1;}, _ga2_boot: () => { if (failBoot) throw Error("boot failed"); return 1; },
    _ga2_load: () => {frame = 20; return 1;},
    _ga2_step: (...pads) => { if (failStep) throw Error("step failed"); steps.push(pads); frame++; return 1; },
    _ga2_render: () => 1, _ga2_width: () => 320, _ga2_frame_number: () => frame,
    HEAPU8: new Uint8Array(1 + 320 * 224 * 4), UTF8ToString: () => "error",
  };
  const encoder = new TextEncoder();
  const context = {
    importScripts() {}, postMessage: (m) => messages.push(m),
    setTimeout: (f) => { const id = ++timerId; timers.set(id, f); return id; },
    clearTimeout: (id) => timers.delete(id), performance: {now: () => 0},
    fetch: async (path) => {
      if (path === "deferred-state") await new Promise((_, reject) => { rejectFetch = reject; });
      return {ok: true, json: async () => ({}),
        arrayBuffer: async () => path === "inputs" ? encoder.encode("1,2,4,8\n2,4,8,16\n4,8,16,32\n8,16,32,64\n").buffer : new Uint8Array(1).buffer};
    },
    prepareRom: async (buffer) => {
      if (buffer === "deferred-rom") await new Promise((_, reject) => { rejectRom = reject; });
      return {v60: [], tiles: [], sprites: []};
    },
    createGA2: async () => fake, self: {location: {href: "https://example.test/worker.js"}},
    URL, TextDecoder, Uint8Array, console,
  };
  vm.runInNewContext(fs.readFileSync("web/worker.js", "utf8"), context);
  const send = async (message) => context.onmessage({data: message});
  const tick = () => { const [id, fn] = timers.entries().next().value; timers.delete(id); fn(); };
  await send({type: "load-rom", buffer: new ArrayBuffer(0), romSelection: 7});
  assert.equal(messages.at(-1).romSelection, 7, "ROM ready stays tagged with its selection");
  const bootMessageStart = messages.length;
  await send({type: "boot", sessionId: 101});
  assert.ok(messages.slice(bootMessageStart).some(m => m.type === "frame"));
  assert.ok(messages.slice(bootMessageStart).every(m => m.sessionId === 101), "all boot status, mode, and frame messages carry their session ID");
  assert.deepEqual(steps.at(-1), [0, 0, 0, 0]);
  await send({type: "inputs", pads: [1, 64, 2, 4], locks: 0});
  await send({type: "inputs", pads: [0, 0, 0, 0], locks: 0});
  tick();
  assert.deepEqual(steps.at(-1), [1, 64, 2, 4], "quick taps survive until one frame");
  tick();
  assert.deepEqual(steps.at(-1), [0, 0, 0, 0], "released taps do not stick");
  await send({type: "inputs", pads: [2, 0, 0, 0], locks: 2048});
  tick(); tick();
  assert.deepEqual(steps.at(-1), [2050, 0, 0, 0], "held input and practice locks persist");
  await send({type: "inputs", pads: [0, 0, 0, 0], locks: 0, cancelPending: true});
  tick();
  assert.deepEqual(steps.at(-1), [0, 0, 0, 0], "focus loss clears held and queued input");
  await send({type: "inputs", pads: [1, 0, 0, 0], locks: 0});
  await send({type: "inputs", pads: [0, 0, 0, 0], locks: 0});
  await send({type: "pause"});
  await send({type: "resume"});
  assert.deepEqual(steps.at(-1), [0, 0, 0, 0], "pause discards unconsumed live taps");
  await send({type: "load-replay", row: {state: "state", inputs: "inputs", startFrame: 20, endFrame: 24}});
  assert.deepEqual(steps.at(-1), [1, 2, 4, 8]);
  await send({type: "inputs", pads: [64, 0, 0, 0], locks: 0});
  await send({type: "inputs", pads: [0, 0, 0, 0], locks: 0});
  tick();
  assert.deepEqual(steps.at(-1), [2, 4, 8, 16], "recorded replay input must not be changed");
  await send({type: "take-control"});
  assert.deepEqual(steps.at(-1), [0, 0, 0, 0], "replay taps do not leak into takeover");
  assert.equal(messages.some(m => m.type === "error"), false);

  // The checkpoint loads but invalid input count makes replay construction fail.
  // Resuming or taking control must not execute a partially replaced session.
  await send({type: "load-replay", row: {state: "state", inputs: "inputs", startFrame: 20, endFrame: 25}});
  assert.equal(messages.at(-1).type, "error");
  const afterBadReplay = steps.length;
  await send({type: "resume"});
  await send({type: "take-control"});
  assert.equal(steps.length, afterBadReplay, "failed replay loading must invalidate the previous session");
  failBoot = true;
  await send({type: "boot"});
  failBoot = false;
  await send({type: "resume"});
  assert.equal(steps.length, afterBadReplay, "failed boot cannot be resumed");
  await send({type: "boot"});
  failStep = true;
  tick();
  failStep = false;
  const afterBadStep = steps.length;
  await send({type: "resume"});
  assert.equal(steps.length, afterBadStep, "failed emulation step cannot be resumed");
  await send({type: "boot"});
  messages.length = 0;

  const replayRequest = send({type: "load-replay", row: {state: "deferred-state", inputs: "inputs", startFrame: 20, endFrame: 24}});
  assert.equal(typeof rejectFetch, "function");
  await send({type: "boot"});
  const beforeStaleReplay = steps.length;
  rejectFetch(Error("old replay failed"));
  await replayRequest;
  assert.equal(messages.some(m => m.type === "error"), false, "obsolete replay failure must not interrupt a newer boot");
  tick();
  assert.equal(steps.length, beforeStaleReplay + 1, "new boot must keep running after stale replay failure");

  const romRequest = send({type: "load-rom", buffer: "deferred-rom"});
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(typeof rejectRom, "function");
  await send({type: "load-rom", buffer: new ArrayBuffer(0)});
  await send({type: "boot"});
  const beforeStaleRom = steps.length;
  rejectRom(Error("old ROM failed"));
  await romRequest;
  assert.equal(messages.some(m => m.type === "error"), false, "obsolete ROM failure must not interrupt a newer boot");
  tick();
  assert.equal(steps.length, beforeStaleRom + 1, "new boot must keep running after stale ROM failure");

  const currentFailure = send({type: "load-replay", row: {state: "deferred-state", inputs: "inputs", startFrame: 20, endFrame: 24}});
  rejectFetch(Error("current replay failed"));
  await currentFailure;
  assert.equal(messages.at(-1).type, "error", "current failures still reach the user");
  assert.match(messages.at(-1).message, /current replay failed/);
  const currentRom = send({type: "load-rom", buffer: "deferred-rom", romSelection: 8});
  await new Promise(resolve => setImmediate(resolve));
  rejectRom(Error("current ROM failed"));
  await currentRom;
  assert.equal(messages.at(-1).type, "error");
  assert.equal(messages.at(-1).romSelection, 8);
  assert.match(messages.at(-1).message, /current ROM failed/);
}

async function testReplayFinishPause() {
  let frame = 0, resolveDigest;
  const messages = [];
  const fake = {
    FS: {mkdir() {}, analyzePath: () => ({exists: true}), writeFile() {}, readFile: () => new Uint8Array([1])},
    _ga2_init: () => 1, _ga2_load: () => { frame = 20; return 1; },
    _ga2_step: () => { frame++; return 1; }, _ga2_save: () => 1,
    _ga2_render: () => 1, _ga2_width: () => 320, _ga2_frame_number: () => frame,
    HEAPU8: new Uint8Array(1 + 320 * 224 * 4), UTF8ToString: () => "error",
  };
  const context = {
    importScripts() {}, postMessage: m => messages.push(m),
    setTimeout() { return 1; },
    clearTimeout() {}, performance: {now: () => 0},
    fetch: async path => ({ok: true, json: async () => ({}),
      arrayBuffer: async () => path === "inputs" ? new TextEncoder().encode("0\n").buffer : new ArrayBuffer(1)}),
    prepareRom: async () => ({v60: [], tiles: [], sprites: []}), createGA2: async () => fake,
    crypto: {subtle: {digest: () => new Promise(resolve => { resolveDigest = resolve; })}},
    self: {location: {href: "https://example.test/worker.js"}}, URL, TextDecoder, Uint8Array, console,
  };
  vm.runInNewContext(fs.readFileSync("web/worker.js", "utf8"), context);
  const send = async message => context.onmessage({data: message});
  await send({type: "load-rom", buffer: new ArrayBuffer(0)});
  await send({type: "load-replay", sessionId: 201, row: {state: "state", inputs: "inputs", startFrame: 20, endFrame: 21, endSha256: "00".repeat(32)}});
  assert.equal(typeof resolveDigest, "function");
  assert.ok(messages.filter(m => ["mode", "frame", "progress"].includes(m.type)).every(m => m.sessionId === 201), "replay output is tagged with its session");
  await send({type: "pause"}); // already sent from the UI just before final progress arrives
  await send({type: "resume"}); // a second queued click must not cancel it either
  resolveDigest(new Uint8Array(32).buffer);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(messages.filter(m => m.type === "complete").length, 1, "late pause/resume clicks must not cancel final replay verification");
  assert.equal(messages.find(m => m.type === "complete").sessionId, 201);
  await send({type: "load-replay", sessionId: 202, row: {state: "state", inputs: "inputs", startFrame: 20, endFrame: 21, endSha256: "00".repeat(32)}});
  await send({type: "take-control", sessionId: 203});
  assert.equal(messages.findLast(m => m.type === "mode").sessionId, 203);
  assert.equal(messages.findLast(m => m.type === "frame").sessionId, 203);
  resolveDigest(new Uint8Array(32).buffer);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(messages.filter(m => m.type === "complete").length, 1, "takeover must still cancel an obsolete verification result");
  assert.equal(frame, 22, "takeover starts live play at the final replay frame");
}

async function testConcurrentWasmCreation() {
  let resolveOld, calls = 0, newSteps = 0, oldSteps = 0, frame = 0;
  const timers = new Map();
  let timerId = 0;
  function runtime(old) {
    return {
      FS: {mkdir() {}, analyzePath: () => ({exists: true}), writeFile() {}},
      _ga2_init: () => 1, _ga2_boot: () => 1,
      _ga2_step: () => { old ? oldSteps++ : newSteps++; frame++; return 1; },
      _ga2_render: () => 1, _ga2_width: () => 320, _ga2_frame_number: () => frame,
      HEAPU8: new Uint8Array(1 + 320 * 224 * 4), UTF8ToString: () => "error",
    };
  }
  const oldRuntime = runtime(true), newRuntime = runtime(false);
  const context = {
    importScripts() {}, postMessage() {},
    setTimeout: (f) => { const id = ++timerId; timers.set(id, f); return id; },
    clearTimeout: (id) => timers.delete(id), performance: {now: () => 0},
    fetch: async () => ({ok: true, json: async () => ({}), arrayBuffer: async () => new Uint8Array(1).buffer}),
    prepareRom: async () => ({v60: [], tiles: [], sprites: []}),
    createGA2: async () => ++calls === 1 ? await new Promise(resolve => { resolveOld = resolve; }) : newRuntime,
    self: {location: {href: "https://example.test/worker.js"}}, URL, TextDecoder, Uint8Array, console,
  };
  vm.runInNewContext(fs.readFileSync("web/worker.js", "utf8"), context);
  const send = async (message) => context.onmessage({data: message});
  const oldRequest = send({type: "load-rom", buffer: new ArrayBuffer(0)});
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(typeof resolveOld, "function");
  await send({type: "load-rom", buffer: new ArrayBuffer(0)});
  await send({type: "boot"});
  assert.equal(newSteps, 1);
  resolveOld(oldRuntime);
  await oldRequest;
  const [id, tick] = timers.entries().next().value;
  timers.delete(id);
  tick();
  assert.equal(newSteps, 2, "stale module creation must not replace the live runtime");
  assert.equal(oldSteps, 0);
}

(async () => {
  await testFrontend();
  await testWorker();
  await testReplayFinishPause();
  await testConcurrentWasmCreation();
  console.log("Browser control and asynchronous session tests passed.");
})().catch(e => { console.error(e.stack || e); process.exitCode = 1; });
