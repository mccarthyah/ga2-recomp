#!/usr/bin/env node
// Deterministic UI/worker control tests; no ROM, real browser or WASM required.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

function events(target = {}) {
  const listeners = {};
  target.addEventListener = (type, cb) => (listeners[type] ||= []).push(cb);
  target.emit = (type, event = {}) => {
    event.preventDefault ||= () => {};
    for (const cb of listeners[type] || []) cb(event);
  };
  return target;
}

function testFrontend() {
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
  }
  const context = {
    Worker: FakeWorker, document, window, navigator: {getGamepads: () => []},
    fetch: async () => ({ok: true, json: async () => []}),
    setInterval() {}, console, ImageData: class {},
  };
  vm.runInNewContext(fs.readFileSync("web/app.js", "utf8"), context);
  worker.onmessage({data: {type: "ready", message: "ready"}});
  worker.onmessage({data: {type: "mode", mode: "live", note: "playing"}});
  element("#screen").focus();
  window.emit("keydown", {code: "KeyZ"});
  window.emit("keyup", {code: "KeyZ"});
  assert.deepEqual(messages.slice(-2).map(x => x.pads[0]), [1, 0], "short keyboard tap must send both edges immediately");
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
}

async function testWorker() {
  const steps = [], messages = [], timers = new Map();
  let timerId = 0, frame = 0;
  const fake = {
    FS: {mkdir() {}, analyzePath: () => ({exists: true}), writeFile() {}},
    _ga2_init: () => {frame = 0; return 1;}, _ga2_boot: () => 1,
    _ga2_load: () => {frame = 20; return 1;},
    _ga2_step: (...pads) => {steps.push(pads); frame++; return 1;},
    _ga2_render: () => 1, _ga2_width: () => 320, _ga2_frame_number: () => frame,
    HEAPU8: new Uint8Array(1 + 320 * 224 * 4), UTF8ToString: () => "error",
  };
  const encoder = new TextEncoder();
  const context = {
    importScripts() {}, postMessage: (m) => messages.push(m),
    setTimeout: (f) => { const id = ++timerId; timers.set(id, f); return id; },
    clearTimeout: (id) => timers.delete(id), performance: {now: () => 0},
    fetch: async (path) => ({ok: true, json: async () => ({}),
      arrayBuffer: async () => path === "inputs" ? encoder.encode("1,2,4,8\n2,4,8,16\n4,8,16,32\n8,16,32,64\n").buffer : new Uint8Array(1).buffer}),
    prepareRom: async () => ({v60: [], tiles: [], sprites: []}),
    createGA2: async () => fake, self: {location: {href: "https://example.test/worker.js"}},
    URL, TextDecoder, Uint8Array, console,
  };
  vm.runInNewContext(fs.readFileSync("web/worker.js", "utf8"), context);
  const send = async (message) => context.onmessage({data: message});
  const tick = () => { const [id, fn] = timers.entries().next().value; timers.delete(id); fn(); };
  await send({type: "load-rom", buffer: new ArrayBuffer(0)});
  await send({type: "boot"});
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
}

(async () => {
  testFrontend();
  await testWorker();
  console.log("Browser keyboard, touch and worker input edge tests passed.");
})().catch(e => { console.error(e.stack || e); process.exitCode = 1; });
