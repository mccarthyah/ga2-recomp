#!/usr/bin/env node
// Reproduce native checkpoints using the same module shipped to browsers.
const fs = require("fs"),
  path = require("path"),
  { execFileSync } = require("child_process");
const { prepareRom } = require("../web/rom.js");
const root = path.resolve(__dirname, ".."),
  site = path.join(root, "build/site");
const read = (p) => fs.readFileSync(path.join(root, p));
function assert(x, message) {
  if (!x) throw Error(message);
}
(async () => {
  const zip = read("ga2.zip");
  const zipBuffer = zip.buffer.slice(
    zip.byteOffset,
    zip.byteOffset + zip.byteLength,
  );
  const regions = await prepareRom(
    zipBuffer,
    JSON.parse(read("tools/ga2_manifest.json")),
  );
  for (const [region, file] of [
    ["v60", "build/program.bin"],
    ["tiles", "build/roms/ga2_tiles.bin"],
    ["sprites", "build/roms/ga2_sprites.bin"],
  ])
    assert(
      Buffer.from(regions[region]).equals(read(file)),
      `${region} differs from native ROM preparation`,
    );
  const create = require(path.join(site, "ga2.js"));
  const m = await create({
    noInitialRun: true,
    wasmBinary: fs.readFileSync(path.join(site, "ga2.wasm")),
  });
  m.FS.mkdir("/input");
  for (const [name, bytes] of Object.entries({
    "program.bin": regions.v60,
    "tiles.bin": regions.tiles,
    "sprites.bin": regions.sprites,
    "settings.bin": read("ga2-settings.bin.txt"),
  }))
    m.FS.writeFile(`/input/${name}`, bytes);
  const checked = (n) => {
    if (!n) throw Error(m.UTF8ToString(m._ga2_error()));
    return n;
  };
  // Artificial display/scanout interventions on the archived aligned v2
  // checkpoint. Expected RGBA hashes are the native PPMs from the controlled
  // reference archives, expanded to eight bits with opaque alpha. The same
  // RGB555 cases were compared to MAME; this test checks the actual WASM path.
  const sha256 = (bytes) => require("crypto").createHash("sha256").update(bytes).digest("hex");
  const referenceState = read("playtest-checkpoints/reference/mame2003-plus/render-controls/native-1558.state");
  assert(
    sha256(referenceState) === "a53322142d18e076d8b295729f6ae79717ee06d1f01b17539411e17fbfe141ce",
    "Unexpected reference checkpoint for video controls",
  );
  // v2 serialization is packed, in the order defined by checkpoint_fields.
  const spriteControl = 17 + 4 + 32 * 4 + 29 * 4 + 0x10000 + 0x2000 + 0x800 + 1 + 0x20000 + 0x80 + 0x20000;
  const ioLatches = spriteControl + 8 + 0x4000 * 2;
  assert(referenceState.subarray(spriteControl, spriteControl + 8).equals(Buffer.from("0000000002030000", "hex")) &&
         referenceState[ioLatches + 14] === 0x86, "Unexpected v2 control layout");
  for (const {name, flip, blank, rgba_sha256: expected} of JSON.parse(read("tests/web_render_reference.json"))) {
    const state = Buffer.from(referenceState);
    state[spriteControl + 2] = flip;
    if (blank) state[ioLatches + 14] &= ~2;
    checked(m._ga2_init());
    m.FS.writeFile("/input/checkpoint.state", state);
    checked(m._ga2_load());
    assert(m._ga2_frame_number() === 1558 && m._ga2_width() === 320, `${name}: unexpected frame or width`);
    const ptr = checked(m._ga2_render());
    const pixels = m.HEAPU8.subarray(ptr, ptr + 320 * 224 * 4);
    assert(sha256(pixels) === expected, `${name}: WASM frame differs from archived native reference`);
  }
  console.log("WebAssembly display blanking and sprite flips match archived native frames.");
  // Replays that formerly stopped in live combat: exercise the same newly
  // lifted paths in the actual WebAssembly runtime, not just the native build.
  const combat = JSON.parse(read("tests/gameplay_regressions.json"));
  for (const c of combat.cases) {
    const combatInputs = read(c.inputs || combat.inputs);
    assert(sha256(combatInputs) === (c.inputs_sha256 || combat.inputs_sha256), `${c.name}: combat input hash mismatch`);
    const combatLines = combatInputs.toString("ascii").trim().split(/\r?\n/);
    assert(combatLines.length === combat.frames && combatLines.every(line => /^\d+$/.test(line)), `${c.name}: invalid combat inputs`);
    const state = read(c.checkpoint);
    assert(sha256(state) === c.checkpoint_sha256, `${c.name}: starting checkpoint hash mismatch`);
    checked(m._ga2_init());
    m.FS.writeFile("/input/checkpoint.state", state);
    checked(m._ga2_load());
    assert(m._ga2_frame_number() === c.start_frame, `${c.name}: bad starting frame`);
    for (const line of combatLines) checked(m._ga2_step(Number(line), 0, 0, 0));
    checked(m._ga2_save());
    assert(m._ga2_frame_number() === c.start_frame + combat.frames &&
           sha256(m.FS.readFile("/output.state")) === c.end_sha256,
           `${c.name}: WebAssembly checkpoint differs from native replay`);
    console.log(`${c.name}: ${combat.frames} WebAssembly frames match the native checkpoint.`);
  }
  checked(m._ga2_init());
  checked(m._ga2_boot());
  checked(m._ga2_step(6144, 0, 0, 0));
  checked(m._ga2_save());
  const native = process.env.GA2_NATIVE || path.join(root, "build/ga2_boot");
  execFileSync(
    native,
    ["--play-stream", "--eeprom", path.join(root, "ga2-settings.bin.txt")],
    {
      cwd: root,
      input: "7168,0,0,0\n",
      stdio: ["pipe", "ignore", "pipe"],
      env: {
        ...process.env,
        GA2_SAVE_STATE: path.join(root, "build/web-boot-check.state"),
        GA2_SAVE_AFTER: "1",
      },
    },
  );
  assert(
    Buffer.from(m.FS.readFile("/output.state")).equals(
      read("build/web-boot-check.state"),
    ),
    "Boot + live frame differs from native",
  );
  console.log("Live boot and frame match native state.");
  const rows = JSON.parse(fs.readFileSync(path.join(site, "replays.json")));
  const id = process.argv.find((arg) => arg.startsWith("--id="))?.slice(5);
  const chosen = process.argv.includes("--all")
    ? rows
    : rows.filter((row) => row.id === (id || "trios/234"));
  assert(chosen.length, "Unknown replay id");
  for (const row of chosen) {
    checked(m._ga2_init());
    m.FS.writeFile(
      "/input/checkpoint.state",
      fs.readFileSync(path.join(site, row.state)),
    );
    checked(m._ga2_load());
    assert(
      m._ga2_frame_number() === row.startFrame,
      `${row.id}: bad starting frame`,
    );
    const lines = fs
      .readFileSync(path.join(site, row.inputs), "utf8")
      .trim()
      .split(/\r?\n/);
    // Check live multi-pad input as well as a byte-identical RGB frame.
    if (row.id === "trios/234") {
      const livePads = [7168, 64, 128, 2];
      execFileSync(
        native,
        ["--play-stream", "--eeprom", path.join(root, "ga2-settings.bin.txt")],
        {
          cwd: root,
          input: livePads.join(",") + "\n",
          stdio: ["pipe", "ignore", "pipe"],
          env: {
            ...process.env,
            GA2_LOAD_STATE: path.join(site, row.state),
            GA2_SAVE_STATE: path.join(root, "build/web-live-check.state"),
            GA2_SAVE_AFTER: String(row.startFrame + 1),
          },
        },
      );
      checked(m._ga2_step(...livePads));
      checked(m._ga2_save());
      assert(
        Buffer.from(m.FS.readFile("/output.state")).equals(
          read("build/web-live-check.state"),
        ),
        "Live multi-pad input differs from native",
      );
      console.log("Live multi-pad controls match native state.");
      checked(m._ga2_load());
      const first = lines[0].split(",").map(Number);
      first[0] &= ~1024;
      const nativeFrame = execFileSync(
        native,
        ["--play-stream", "--eeprom", path.join(root, "ga2-settings.bin.txt")],
        {
          cwd: root,
          input: first.join(",") + "\n",
          env: { ...process.env, GA2_LOAD_STATE: path.join(site, row.state) },
          maxBuffer: 1000000,
        },
      );
      checked(m._ga2_step(...first));
      const width = m._ga2_width();
      const ptr = checked(m._ga2_render());
      const header = Buffer.from(`P6\n${width} 224\n255\n`);
      assert(
        nativeFrame.subarray(0, header.length).equals(header),
        "Native PPM header mismatch",
      );
      const rgb = nativeFrame.subarray(header.length),
        rgba = m.HEAPU8.subarray(ptr, ptr + width * 224 * 4);
      assert(rgb.length === width * 224 * 3, "Native frame size mismatch");
      for (let i = 0, j = 0; i < rgb.length; i += 3, j += 4)
        if (
          rgb[i] !== rgba[j] ||
          rgb[i + 1] !== rgba[j + 1] ||
          rgb[i + 2] !== rgba[j + 2]
        )
          throw Error(`RGB mismatch at pixel ${i / 3}`);
      lines.shift();
      console.log("WebAssembly RGB frame matches the native renderer.");
    }
    for (const line of lines) {
      const p = line.split(",").map(Number);
      while (p.length < 4) p.push(0);
      checked(m._ga2_step(...p));
    }
    checked(m._ga2_save());
    const digest = require("crypto")
      .createHash("sha256")
      .update(m.FS.readFile("/output.state"))
      .digest("hex");
    assert(
      m._ga2_frame_number() === row.endFrame && digest === row.endSha256,
      `${row.id}: final checkpoint mismatch`,
    );
    console.log(
      `${row.label}: frame ${row.endFrame} matches native checkpoint`,
    );
  }
})().catch((e) => {
  console.error(e.stack || e);
  process.exitCode = 1;
});
