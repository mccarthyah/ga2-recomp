/* The emulator runs in a worker so slow frames never freeze the controls. */
importScripts("rom.js", "ga2.js");
let moduleGA2,
  ready = false,
  sessionValid = false,
  running = false,
  timer = 0,
  generation = 0,
  sessionId = 0;
let replay = null,
  position = 0,
  speed = 1,
  livePads = [0, 0, 0, 0],
  pendingPresses = [0, 0, 0, 0],
  locks = 0;
const send = (type, data = {}) => postMessage({
  type, ...data, ...(data.romSelection === undefined ? { sessionId } : {}),
});
const status = (message) => send("status", { message });
const fetchBytes = async (path) => {
  const r = await fetch(path);
  if (!r.ok) throw Error(`Could not load ${path} (${r.status})`);
  return new Uint8Array(await r.arrayBuffer());
};
function checked(result) {
  if (!result) throw Error(moduleGA2.UTF8ToString(moduleGA2._ga2_error()));
  return result;
}
function stop() {
  running = false;
  pendingPresses.fill(0);
  clearTimeout(timer);
  generation++;
}
function render() {
  const ptr = checked(moduleGA2._ga2_render()),
    width = moduleGA2._ga2_width();
  const pixels = moduleGA2.HEAPU8.slice(ptr, ptr + width * 224 * 4);
  postMessage(
    {
      type: "frame",
      sessionId,
      width,
      pixels: pixels.buffer,
      frame: moduleGA2._ga2_frame_number(),
    },
    [pixels.buffer],
  );
}
function parseReplay(text, row) {
  const lines = text.trim().split(/\r?\n/);
  if (lines.length !== row.endFrame - row.startFrame)
    throw Error("Replay input count does not match its checkpoint.");
  return lines.map((line, i) => {
    const fields = line.split(",");
    if (
      (fields.length !== 1 && fields.length !== 4) ||
      fields.some((x) => !/^\d+$/.test(x))
    )
      throw Error(`Invalid replay input at line ${i + 1}`);
    const pads = fields.map(Number);
    while (pads.length < 4) pads.push(0);
    if (pads[0] > 32767 || pads[1] > 1023 || pads[2] > 511 || pads[3] > 511)
      throw Error(`Replay input out of range at line ${i + 1}`);
    return pads;
  });
}
async function finishReplay(row, token) {
  checked(moduleGA2._ga2_save());
  const bytes = moduleGA2.FS.readFile("/output.state");
  const hash = Array.from(
    new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
    (b) => b.toString(16).padStart(2, "0"),
  ).join("");
  if (token !== generation) return;
  if (hash !== row.endSha256)
    throw Error(
      "Replay reached its final frame, but its state differs from the native checkpoint.",
    );
  send("complete", {
    message:
      "Replay verified: the final state matches the native checkpoint byte-for-byte.",
    verified: true,
  });
}
function pump(token) {
  if (!running || token !== generation) return;
  try {
    const started = performance.now();
    const count = replay ? Math.min(speed, replay.inputs.length - position) : 1;
    for (let i = 0; i < count; i++) {
      const pads = replay
        ? replay.inputs[position++]
        : livePads.map((pad, index) => pad | pendingPresses[index] | (index === 0 ? locks : 0));
      checked(moduleGA2._ga2_step(...pads));
      if (!replay) pendingPresses.fill(0);
    }
    render();
    if (replay)
      send("progress", {
        position,
        total: replay.inputs.length,
        frame: moduleGA2._ga2_frame_number(),
      });
    if (replay && position === replay.inputs.length) {
      running = false;
      const row = replay.row;
      finishReplay(row, token).catch((e) => {
        if (token === generation) send("error", { message: e.message });
      });
      return;
    }
    // At most 60 updates/second: replay batches advance up to `speed` frames.
    const delay = Math.max(0, 1000 / 60 - (performance.now() - started));
    timer = setTimeout(() => pump(token), delay);
  } catch (e) {
    stop();
    sessionValid = false;
    send("error", { message: e.message });
  }
}
function start() {
  if (!ready) throw Error("Load the ROM first.");
  if (!sessionValid) throw Error("Start a new game or reload a replay first.");
  if (!running) {
    running = true;
    pump(++generation);
  }
}
onmessage = async (event) => {
  const msg = event.data;
  if (["boot", "load-replay", "take-control"].includes(msg.type) && msg.sessionId !== undefined)
    sessionId = msg.sessionId;
  let asyncGeneration;
  try {
    if (msg.type === "load-rom") {
      stop();
      sessionValid = false;
      ready = false;
      replay = null;
      const token = (asyncGeneration = generation);
      send("status", {message: "Checking the ROM archive locally…", romSelection: msg.romSelection});
      const manifest = await (await fetch("manifest.json")).json();
      const regions = await prepareRom(msg.buffer, manifest);
      if (token !== generation) return;
      send("status", {message: "Starting the WebAssembly runtime…", romSelection: msg.romSelection});
      if (!moduleGA2) {
        const instance = await createGA2({
          noInitialRun: true,
          locateFile: (f) => new URL(f, self.location.href).href,
        });
        // Do not publish a module created by a superseded ROM load.
        if (token !== generation) return;
        moduleGA2 = instance;
      }
      if (token !== generation) return;
      const fs = moduleGA2.FS;
      try {
        fs.mkdir("/input");
      } catch (e) {
        if (!fs.analyzePath("/input").exists) throw e;
      }
      fs.writeFile("/input/program.bin", regions.v60);
      fs.writeFile("/input/tiles.bin", regions.tiles);
      fs.writeFile("/input/sprites.bin", regions.sprites);
      const settings = await fetchBytes("settings.bin");
      if (token !== generation) return;
      fs.writeFile("/input/settings.bin", settings);
      checked(moduleGA2._ga2_init());
      ready = true;
      send("ready", {
        message: "ROM verified locally. Choose a replay or boot the game.",
        romSelection: msg.romSelection,
      });
    } else if (msg.type === "load-replay") {
      stop();
      sessionValid = false;
      const token = (asyncGeneration = generation);
      if (!ready) throw Error("Load the ROM first.");
      status("Loading recorded checkpoint and inputs…");
      const [state, inputs] = await Promise.all([
        fetchBytes(msg.row.state),
        fetchBytes(msg.row.inputs),
      ]);
      if (token !== generation) return;
      checked(moduleGA2._ga2_init());
      moduleGA2.FS.writeFile("/input/checkpoint.state", state);
      checked(moduleGA2._ga2_load());
      if (moduleGA2._ga2_frame_number() !== msg.row.startFrame)
        throw Error("Checkpoint frame does not match the replay catalog.");
      replay = {
        row: msg.row,
        inputs: parseReplay(new TextDecoder().decode(inputs), msg.row),
      };
      position = 0;
      send("mode", { mode: "replay", note: msg.row.note });
      render();
      sessionValid = true;
      start();
    } else if (msg.type === "boot") {
      stop();
      sessionValid = false;
      if (!ready) throw Error("Load the ROM first.");
      status("Booting the game…");
      checked(moduleGA2._ga2_init());
      checked(moduleGA2._ga2_boot());
      replay = null;
      send("mode", {
        mode: "live",
        note: "Live play from boot. Audio is not implemented.",
      });
      render();
      sessionValid = true;
      start();
    } else if (msg.type === "pause") {
      // A pause sent just before the final progress message can arrive while
      // the stopped replay is being verified. Do not cancel that verification.
      if (!(sessionValid && replay && position === replay.inputs.length && !running)) stop();
      send("paused");
    } else if (msg.type === "resume") {
      // A queued second click can also arrive after the final frame. Leave the
      // replay stopped and its pending verification intact.
      if (sessionValid && replay && position === replay.inputs.length) {
        send("paused");
        return;
      }
      start();
      send("resumed");
    } else if (msg.type === "take-control") {
      stop();
      if (!ready) throw Error("Load the ROM first.");
      if (!sessionValid) throw Error("Start a new game or reload a replay first.");
      replay = null;
      send("mode", {
        mode: "live",
        note: "Live control from the current replay frame.",
      });
      start();
    } else if (msg.type === "inputs") {
      // Preserve a press/release that reaches the worker between emulated
      // frames. Replays remain exact; pauses and focus loss discard the queue.
      if (msg.cancelPending) pendingPresses.fill(0);
      else if (running && !replay)
        for (let i = 0; i < 4; ++i) pendingPresses[i] |= msg.pads[i] & ~livePads[i];
      livePads = msg.pads;
      locks = msg.locks;
    } else if (msg.type === "speed") {
      speed = [1, 2, 4, 8, 16].includes(msg.value) ? msg.value : 1;
    }
  } catch (e) {
    // A superseded asynchronous load must not stop or overwrite the status of
    // a newer boot, replay, or ROM selection when its request fails late.
    if (asyncGeneration !== undefined && asyncGeneration !== generation) return;
    stop();
    send("error", { message: e.message || String(e),
                    ...(msg.type === "load-rom" ? {romSelection: msg.romSelection} : {}) });
  }
};
