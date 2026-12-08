#!/usr/bin/env node
// Independently compare a recorded jump trial on native and WebAssembly cores.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const {execFileSync} = require('child_process');
const root = path.resolve(__dirname, '..');
const args = process.argv.slice(2);
if (args.length !== 2) {
  console.error('Usage: node tools/check_jump_web.cjs <matrix.json> <case-id>');
  process.exit(2);
}
const hash = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
function assert(test, message) { if (!test) throw Error(message); }
(async () => {
  const matrixPath = path.resolve(args[0]);
  const matrix = JSON.parse(fs.readFileSync(matrixPath, 'utf8'));
  const trial = matrix.results.find(r => r.id === args[1]);
  assert(trial && trial.status === 'completed', 'A completed case is required');
  const checkpoint = path.resolve(root, matrix.checkpoint);
  assert(hash(fs.readFileSync(checkpoint)) === matrix.checkpoint_sha256, 'Checkpoint hash mismatch');
  assert(hash(fs.readFileSync(path.join(root, 'build/program.bin'))) === matrix.program_sha256, 'Program hash mismatch');
  assert(hash(fs.readFileSync(path.join(root, 'ga2-settings.bin.txt'))) === matrix.eeprom_sha256, 'EEPROM hash mismatch');
  const input = fs.readFileSync(path.join(path.dirname(matrixPath), trial.id, 'inputs.txt'));
  assert(hash(input) === trial.inputs_sha256, 'Input hash mismatch');
  const lines = input.toString('ascii').trim().split(/\r?\n/);
  assert(lines.length === trial.planned_frames, 'Input length mismatch');
  const create = require(path.join(root, 'build/site/ga2.js'));
  const m = await create({noInitialRun: true, wasmBinary: fs.readFileSync(path.join(root, 'build/site/ga2.wasm'))});
  m.FS.mkdir('/input');
  for (const [local, target] of [['build/program.bin','program.bin'], ['build/roms/ga2_tiles.bin','tiles.bin'],
      ['build/roms/ga2_sprites.bin','sprites.bin'], ['ga2-settings.bin.txt','settings.bin']])
    m.FS.writeFile('/input/' + target, fs.readFileSync(path.join(root, local)));
  const checked = result => { if (!result) throw Error(m.UTF8ToString(m._ga2_error())); return result; };
  checked(m._ga2_init()); m.FS.writeFile('/input/checkpoint.state', fs.readFileSync(checkpoint)); checked(m._ga2_load());
  for (const line of lines) {
    const pads = line.split(',').map(Number); assert(pads.length === 4, 'Invalid pad input');
    checked(m._ga2_step(...pads));
  }
  checked(m._ga2_save());
  const wasmState = Buffer.from(m.FS.readFile('/output.state'));
  assert(hash(wasmState) === trial.end_state_sha256, 'WebAssembly checkpoint differs from recorded native result');
  const native = process.env.GA2_NATIVE || path.join(root, 'build/ga2_boot');
  const result = execFileSync(native, ['--play-stream','--eeprom',path.join(root,'ga2-settings.bin.txt')], {
    cwd: root, input, env: {...process.env, GA2_LOAD_STATE: checkpoint}, maxBuffer: 1024*1024,
  });
  const width = m._ga2_width();
  const header = Buffer.from(`P6\n${width} 224\n255\n`);
  // Every non-drawn native frame outputs exactly one newline; only the last is drawn.
  const prefix = trial.planned_frames - 1;
  assert(result.subarray(0, prefix).equals(Buffer.alloc(prefix, 10)), 'Native frame acknowledgements differ');
  assert(result.subarray(prefix, prefix + header.length).equals(header), 'Native PPM header differs');
  const rgb = result.subarray(prefix + header.length);
  assert(rgb.length === width * 224 * 3, 'Native frame length differs');
  const ptr = checked(m._ga2_render()), rgba = m.HEAPU8.subarray(ptr, ptr + width * 224 * 4);
  for (let i=0,j=0; i<rgb.length; i+=3,j+=4)
    if (rgb[i]!==rgba[j] || rgb[i+1]!==rgba[j+1] || rgb[i+2]!==rgba[j+2]) throw Error(`RGB mismatch at pixel ${i/3}`);
  console.log(`${matrix.scenario}/${trial.id}: WebAssembly state and final RGB match native (${trial.planned_frames} frames).`);
})().catch(error => { console.error(error.stack || error); process.exitCode = 1; });
