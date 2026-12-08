(() => {
  const $ = (selector) => document.querySelector(selector);
  const worker = new Worker("worker.js");
  const canvas = $("#screen"),
    ctx = canvas.getContext("2d", { alpha: false });
  const rom = $("#rom"),
    select = $("#replay"),
    watch = $("#watch"),
    boot = $("#boot");
  const pause = $("#pause"),
    take = $("#take"),
    mode = $("#mode"),
    frame = $("#frame");
  const progress = $("#progress"),
    progressText = $("#progress-text"),
    bar = $("#bar");
  const player = $("#player"),
    speed = $("#speed"),
    health = $("#health"),
    magic = $("#magic");
  let rows = [],
    romSelection = 0,
    sessionId = 0,
    workerFailed = false,
    loaded = false,
    active = false,
    paused = false,
    keyboard = 0;
  const touches = new Map();
  // Keep existing controllers in their player slots when another disconnects.
  const gamepadSlots = new Map();
  const keys = {
    ArrowLeft: 128,
    ArrowRight: 64,
    ArrowUp: 32,
    ArrowDown: 16,
    KeyZ: 1,
    KeyX: 2,
    KeyC: 4,
    Enter: 256,
    Digit5: 512,
  };
  const status = (text, error = false) => {
    $("#status-text").textContent = text;
    $("#status").classList.toggle("error", error);
  };
  const post = (type, data = {}) => worker.postMessage({ type, ...data });
  fetch("replays.json")
    .then((r) => {
      if (!r.ok) throw Error("Replay catalog unavailable");
      return r.json();
    })
    .then((data) => {
      rows = data;
      select.replaceChildren(
        ...rows.map((row) => {
          const o = document.createElement("option");
          o.value = row.id;
          o.textContent = row.label;
          return o;
        }),
      );
    })
    .catch((e) => { if (!workerFailed) status(e.message, true); });
  rom.addEventListener("change", async () => {
    if (workerFailed || !rom.files.length) return;
    const file = rom.files[0], selection = ++romSelection;
    ++sessionId; // Ignore already-posted messages from the old session.
    // Cancel the current worker operation immediately, not after file reading.
    post("pause");
    keyboard = 0;
    touches.clear();
    post("inputs", {pads: [0, 0, 0, 0], locks: 0, cancelPending: true});
    previous = "";
    $("#filename").textContent = file.name;
    loaded = active = paused = false;
    watch.disabled =
      boot.disabled =
      select.disabled =
      pause.disabled =
      take.disabled =
        true;
    progress.hidden = true;
    $("#placeholder").hidden = false;
    if (file.size > 100 * 1024 * 1024) {
      status("ROM archive exceeds 100 MB.", true);
      return;
    }
    status("Reading ROM archive locally…");
    try {
      const buffer = await file.arrayBuffer();
      if (selection !== romSelection) return;
      worker.postMessage({ type: "load-rom", buffer, romSelection: selection }, [buffer]);
    } catch (e) {
      if (selection === romSelection) status(`Cannot read archive: ${e.message}`, true);
    }
  });
  watch.onclick = () => {
    const row = rows.find((r) => r.id === select.value);
    if (!loaded || !row) return;
    active = false;
    pause.disabled = take.disabled = true;
    paused = false;
    pause.textContent = "Pause";
    progress.hidden = false;
    bar.style.width = "0%";
    post("load-replay", { row, sessionId: ++sessionId });
    canvas.focus();
  };
  boot.onclick = () => {
    if (!loaded) return;
    active = false;
    pause.disabled = take.disabled = true;
    paused = false;
    pause.textContent = "Pause";
    progress.hidden = true;
    post("boot", { sessionId: ++sessionId });
    canvas.focus();
  };
  pause.onclick = () => {
    if (!active) return;
    paused = !paused;
    pause.textContent = paused ? "Resume" : "Pause";
    post(paused ? "pause" : "resume");
  };
  take.onclick = () => {
    if (!active) return;
    active = false;
    pause.disabled = take.disabled = true;
    paused = false;
    pause.textContent = "Pause";
    progress.hidden = true;
    post("take-control", { sessionId: ++sessionId });
    canvas.focus();
  };
  speed.onchange = () => post("speed", { value: Number(speed.value) });
  worker.onmessage = ({ data }) => {
    if (workerFailed) return;
    if (data.romSelection !== undefined && data.romSelection !== romSelection) return;
    if (data.sessionId !== undefined && data.sessionId !== sessionId) return;
    // Ignore frames and errors from the previous session while a ROM is loading.
    if (!loaded && data.romSelection === undefined &&
        ["mode", "frame", "progress", "complete", "error"].includes(data.type)) return;
    if (data.type === "ready") {
      loaded = true;
      watch.disabled = boot.disabled = select.disabled = false;
      status(data.message);
    } else if (data.type === "status") status(data.message);
    else if (data.type === "mode") {
      active = true;
      paused = false;
      pause.disabled = false;
      take.disabled = data.mode !== "replay";
      mode.textContent =
        data.mode === "replay" ? "RECORDED REPLAY" : "LIVE PLAY";
      status(data.note);
    } else if (data.type === "frame") {
      if (canvas.width !== data.width) canvas.width = data.width;
      ctx.putImageData(
        new ImageData(new Uint8ClampedArray(data.pixels), data.width, 224),
        0,
        0,
      );
      frame.textContent = `FRAME ${data.frame.toLocaleString()}`;
      $("#placeholder").hidden = true;
    } else if (data.type === "progress") {
      const percent = Math.round((data.position * 100) / data.total);
      progressText.textContent = `${percent}%`;
      bar.style.width = `${percent}%`;
      if (data.position === data.total) pause.disabled = true;
    } else if (data.type === "complete") {
      paused = true;
      pause.disabled = true;
      pause.textContent = "Resume";
      status(data.message);
    } else if (data.type === "error") {
      active = false;
      paused = true;
      pause.disabled = take.disabled = true;
      pause.textContent = "Resume";
      status(data.message, true);
    }
  };
  worker.onerror = (e) => {
    workerFailed = true;
    ++romSelection;
    ++sessionId;
    loaded = active = paused = false;
    rom.disabled = watch.disabled = boot.disabled = select.disabled =
      pause.disabled = take.disabled = true;
    progress.hidden = true;
    worker.terminate();
    status(
      `Browser worker failed: ${e.message}. Check the WebAssembly build and reload the page.`,
      true,
    );
  };
  window.addEventListener("keydown", (e) => {
    const b = keys[e.code];
    if (
      b &&
      (document.activeElement === canvas ||
        (active && document.activeElement === document.body))
    ) {
      e.preventDefault();
      keyboard |= b;
      updateInputs();
    }
  });
  window.addEventListener("keyup", (e) => {
    const b = keys[e.code];
    if (b) {
      keyboard &= ~b;
      updateInputs();
      if (document.activeElement === canvas) e.preventDefault();
    }
  });
  function releaseInputs() {
    keyboard = 0;
    touches.clear();
    updateInputs(true);
  }
  window.addEventListener("blur", releaseInputs);
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) releaseInputs();
  });
  document.querySelectorAll("[data-mask]").forEach((button) => {
    const bit = Number(button.dataset.mask);
    button.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      button.setPointerCapture(e.pointerId);
      touches.set(e.pointerId, bit);
      updateInputs();
    });
    for (const name of ["pointerup", "pointercancel", "lostpointercapture"])
      button.addEventListener(name, (e) => {
        touches.delete(e.pointerId);
        updateInputs();
      });
  });
  function gamepadMask(pad, index) {
    const pressed = (i) => pad.buttons[i]?.pressed,
      x = pad.axes[0] || 0,
      y = pad.axes[1] || 0;
    return (
      (pressed(2) ? 1 : 0) |
      (pressed(0) ? 2 : 0) |
      (pressed(3) ? 4 : 0) |
      (pressed(13) || y > 0.35 ? 16 : 0) |
      (pressed(12) || y < -0.35 ? 32 : 0) |
      (pressed(15) || x > 0.35 ? 64 : 0) |
      (pressed(14) || x < -0.35 ? 128 : 0) |
      (pressed(9) ? 256 : 0) |
      (index < 2 && pressed(8) ? 512 : 0)
    );
  }
  let previous = "";
  function updateInputs(cancelPending = false) {
    if (!loaded) return;
    const pads = [0, 0, 0, 0];
    if (!document.hidden) {
      // Some embedded or non-secure browser contexts expose getGamepads but
      // reject calls. Keyboard and touch must still work in those contexts.
      try {
        const controllers = navigator.getGamepads
          ? Array.from(navigator.getGamepads()).filter(
              (p) => p?.connected && p.mapping === "standard",
            )
          : [];
        const connected = new Set(controllers.map((pad) => pad.index));
        for (const index of gamepadSlots.keys())
          if (!connected.has(index)) gamepadSlots.delete(index);
        for (const pad of controllers) {
          if (!gamepadSlots.has(pad.index)) {
            const used = new Set(gamepadSlots.values());
            const slot = [0, 1, 2, 3].find((i) => !used.has(i));
            if (slot === undefined) continue;
            gamepadSlots.set(pad.index, slot);
          }
          const slot = gamepadSlots.get(pad.index);
          pads[slot] |= gamepadMask(pad, slot);
        }
      } catch { /* Gamepad access is optional; retain slot assignments. */ }
      const p = Number(player.value);
      let mask = keyboard;
      for (const bit of touches.values()) mask |= bit;
      if (p > 1) mask &= ~512;
      pads[p] |= mask;
    }
    const locks = (health.checked ? 4096 : 0) | (magic.checked ? 2048 : 0);
    const key = pads.join(",") + ":" + locks;
    if (key !== previous || cancelPending) {
      previous = key;
      post("inputs", { pads, locks, cancelPending });
    }
  }
  // Gamepads do not emit per-button events; keyboard and touch post immediately.
  setInterval(updateInputs, 16);
})();
