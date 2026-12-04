#!/usr/bin/env node
const fs = require("fs"),
  assert = require("assert/strict");
const { prepareRom } = require("../web/rom.js");
(async () => {
  const zip = fs.readFileSync("ga2.zip");
  const buffer = zip.buffer.slice(
    zip.byteOffset,
    zip.byteOffset + zip.byteLength,
  );
  const manifest = JSON.parse(
    fs.readFileSync("tools/ga2_manifest.json", "utf8"),
  );
  const image = await prepareRom(buffer, manifest);
  assert.deepEqual(
    Buffer.from(image.v60),
    fs.readFileSync("build/program.bin"),
  );
  assert.deepEqual(
    Buffer.from(image.tiles),
    fs.readFileSync("build/roms/ga2_tiles.bin"),
  );
  assert.deepEqual(
    Buffer.from(image.sprites),
    fs.readFileSync("build/roms/ga2_sprites.bin"),
  );
  await assert.rejects(
    () => prepareRom(new Uint8Array(40).buffer, manifest),
    /ZIP/,
  );
  const wrong = structuredClone(manifest);
  wrong.chips[Object.keys(wrong.chips)[0]].sha1 =
    "0000000000000000000000000000000000000000";
  await assert.rejects(() => prepareRom(buffer, wrong), /hash mismatch/);
  console.log(
    "Browser ROM assembly matches native; bad archives and mismatched chips are rejected.",
  );
})().catch((e) => {
  console.error(e.stack || e);
  process.exitCode = 1;
});
