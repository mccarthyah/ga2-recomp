#!/usr/bin/env python3
"""Compare opening HUD phase with a diagnostic edit or natural input alignment.

This is not a hardware validation, a cross-emulator save-state conversion, or a
runtime timing fix. The default uses an archived checkpoint and two-byte edit;
--natural starts from native boot and waits longer before character selection.
Both use fresh-boot clean MAME input. No source checkpoints are changed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import zipfile

from mame_opening_differential import timelines
from mame_reference import ROOT, PIN, checked_inputs, driver_entries, sha256, validate_reference_archive
from mame_video_state_probe import compile_host, host_run
from play_ga2 import Guest, default_exe

BASE = ROOT / 'playtest-checkpoints/reference/mame2003-plus'
CASE = BASE / 'opening-differential/aligned-controls/jump'
STATE = BASE / 'opening-alignment/native-baseline-1519.state'
STATE_HASH = 'c5678f80e9ae6f2be24c32151cbbb0c441fa9bcbe57cc8c1d6aea25d9f5412bd'
REFERENCE_HASH = '1b5a46d01d63740e3bfeb209f5c3109f4338eabdf2c61c495ac512474ffd2df9'
WORK_START = 17 + 4 + 32 * 4 + 29 * 4
HUD_OFFSETS = (0x4a98, 0x4a9c)
HEADER = b'P6\n320 224\n255\n'


def modified_checkpoint(state, reference, offsets=HUD_OFFSETS):
    """Only edit selected HUD bytes in the known little-endian checkpoint."""
    if hashlib.sha256(state).hexdigest() != STATE_HASH or hashlib.sha256(reference).hexdigest() != REFERENCE_HASH:
        raise ValueError('unexpected checkpoint or reference RAM hash')
    if state[:17] != b'GA2-WORLD-STATE-2' or struct.unpack_from('<I', state, 17)[0] != 1519 or len(reference) != 0x10000:
        raise ValueError('unexpected checkpoint or RAM format')
    if tuple(state[WORK_START + i] for i in HUD_OFFSETS) != (1, 19) or tuple(reference[i] for i in HUD_OFFSETS) != (2, 9):
        raise ValueError('unexpected HUD bytes')
    if not offsets or len(set(offsets)) != len(offsets) or any(i not in HUD_OFFSETS for i in offsets):
        raise ValueError('unsupported HUD intervention offsets')
    result = bytearray(state)
    for i in offsets:
        result[WORK_START + i] = reference[i]
    return bytes(result)


def compare_frames(native, reference):
    if not native.startswith(HEADER) or not reference.startswith(HEADER):
        raise ValueError('expected 320x224 binary PPM')
    n, r = native[len(HEADER):], reference[len(HEADER):]
    if len(n) != 320 * 224 * 3 or len(r) != len(n):
        raise ValueError('incomplete frame')
    mismatches = []
    error = 0
    for i in range(0, len(n), 3):
        a = tuple(c >> 3 for c in n[i:i + 3])
        b = tuple(c >> 3 for c in r[i:i + 3])
        if a != b:
            mismatches.append(i // 3)
            error += sum(abs(x - y) for x, y in zip(a, b))
    outside_hud = sum(not (210 <= i % 320 <= 271 and 12 <= i // 320 <= 19) for i in mismatches)
    bounds = None if not mismatches else [min(i % 320 for i in mismatches), min(i // 320 for i in mismatches),
                                           max(i % 320 for i in mismatches), max(i // 320 for i in mismatches)]
    return {'mismatched_pixels': len(mismatches), 'outside_hud': outside_hud, 'bounds': bounds, 'channel_error': error}


def capture_native(exe, seed, state, rows, dest, base_frame=1519):
    dest.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
    env.update(GA2_LOAD_STATE=str(state), GA2_RAM_DUMP=f'{base_frame}:{base_frame + 399}',
               GA2_RAM_DUMP_PATH=str(dest / 'ram.bin'))
    guest = Guest(seed, exe, environment=env)
    try:
        for i, row in enumerate(rows):
            frame = base_frame + 1 + i
            pads = list(map(int, row.split(',')))
            capture = (frame - base_frame) % 10 == 0
            pads[0] = pads[0] & ~1024 if capture else pads[0] | 1024
            result = guest.step(pads)
            if capture:
                width, pixels = result
                if width != 320 or len(pixels) != 320 * 224 * 3:
                    raise ValueError('unexpected native frame dimensions')
                (dest / f'frame-{frame:06}.ppm').write_bytes(HEADER + pixels)
    finally:
        guest.close()
    ram = (dest / 'ram.bin').read_bytes()
    if len(ram) != 400 * 0x10000:
        raise ValueError('incomplete native RAM trace')
    results = {}
    for slot in (0, 8, 9):
        name = 'p1' if slot == 0 else f'slot{slot}'
        samples = b''.join(ram[i * 0x10000 + 0xa0 + slot * 160:i * 0x10000 + 0xa0 + (slot + 1) * 160] for i in range(400))
        (dest / f'{name}.bin').write_bytes(samples)
        reference = (CASE / f'mame.{name}').read_bytes()
        if len(reference) != 401 * 160:
            raise ValueError('unexpected archived MAME object samples')
        results[name] = [i + 1 for i in range(400) if samples[i * 160:(i + 1) * 160] != reference[(i + 1) * 160:(i + 2) * 160]]
    return results


def capture_natural_checkpoint(exe, seed, output, delay=29):
    """Boot normally; delay selection rather than modifying guest RAM."""
    native, _ = timelines('jump', 401, -576, delay)
    base = 1519 + delay
    env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
    env.update(GA2_SAVE_STATE=str(output), GA2_SAVE_AFTER=str(base))
    guest = Guest(seed, exe, environment=env)
    try:
        for row in native[:base]:
            guest.step((row[0] | 1024, 0, 0, 0))
    finally:
        guest.close()
    if not output.is_file():
        raise ValueError('native boot did not produce the expected checkpoint')
    return base


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True, type=Path, help='clean pinned and built MAME checkout')
    p.add_argument('--rom', required=True, type=Path, help='validated local historical ga2j.zip')
    p.add_argument('--seed', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--output', required=True, type=Path, help='new output directory')
    p.add_argument('--bytes', choices=('both', 'countdown', 'index'), default='both',
                   help='which recorded HUD animation bytes to substitute (diagnostic only)')
    p.add_argument('--natural', action='store_true',
                   help='boot without RAM edits and wait 29 more frames at character selection')
    args = p.parse_args()
    try:
        source, rom, seed, exe = (x.resolve() for x in (args.source, args.rom, args.seed, args.exe))
        validate_reference_archive(rom, driver_entries(source))
        if rom.name != 'ga2j.zip' or len(seed.read_bytes()) != 128:
            raise ValueError('requires ga2j.zip and a 128-byte seed')
        if args.natural and args.bytes != 'both':
            raise ValueError('--bytes is for the checkpoint-edit experiment, not --natural')
        offsets = {'both': HUD_OFFSETS, 'countdown': (HUD_OFFSETS[0],), 'index': (HUD_OFFSETS[1],)}[args.bytes]
        if args.natural:
            if sha256(STATE) != STATE_HASH or sha256(CASE / 'mame.baseline.ram') != REFERENCE_HASH:
                raise ValueError('unexpected checkpoint or reference RAM hash')
            modified = None
        else:
            modified = modified_checkpoint(STATE.read_bytes(), (CASE / 'mame.baseline.ram').read_bytes(), offsets)
        native_rows = (CASE / 'native-input.txt').read_text(encoding='ascii').splitlines()[1519:]
        ref_rows = (CASE / 'mame-input.txt').read_text(encoding='ascii').splitlines()
        if len(native_rows) != 400 or len(ref_rows) != 4419 or ref_rows[-1] != '0,0,0,0':
            raise ValueError('unexpected archived input length or final reference input')
        args.output.mkdir(parents=True, exist_ok=False)
        out = args.output.resolve()
        state = out / ('natural.state' if args.natural else 'intervention.state')
        if args.natural:
            comparison_base = capture_natural_checkpoint(exe, seed, state)
            comparison_label = 'natural'
        else:
            state.write_bytes(modified)
            comparison_base = 1519
            comparison_label = 'intervention'
        inputs = out / 'mame-input-extended.txt'
        inputs.write_text('\n'.join(ref_rows + ['0,0,0,0']) + '\n', encoding='ascii')
        checked_inputs(inputs)
        host = out / 'reference-host'
        core_hash = compile_host(source, host)
        refdir = host_run(host, rom, seed, out, 'mame', inputs, 4420, 4030, 10)
        originals = capture_native(exe, seed, STATE.resolve(), native_rows, out / 'native-original')
        comparison = capture_native(exe, seed, state, native_rows, out / f'native-{comparison_label}', comparison_base)
        results = []
        for offset in range(10, 401, 10):
            ref_frame = 4019 + offset + 1  # locally observed video phase
            ref = (refdir / f'frame-{ref_frame:06}.ppm').read_bytes()
            pair = {'native_frame': 1519 + offset, 'mame_frame': ref_frame}
            if args.natural:
                pair['natural_native_frame'] = comparison_base + offset
            for label, frame in (('original', 1519 + offset), (comparison_label, comparison_base + offset)):
                data = (out / f'native-{label}' / f'frame-{frame:06}.ppm').read_bytes()
                pair[label] = compare_frames(data, ref)
            results.append(pair)
        summary = {'qualification': 'Finite opening replay; no full-state or hardware equivalence. Checkpoint edits, when used, are diagnostic only.',
                   'reference_commit': PIN, 'core_sha256': core_hash, 'rom_sha256': sha256(rom), 'seed_sha256': sha256(seed),
                   'native_exe_sha256': sha256(exe), 'checkpoint_sha256': sha256(STATE),
                   'reference_baseline_ram_sha256': sha256(CASE / 'mame.baseline.ram'),
                   'native_input_sha256': sha256(CASE / 'native-input.txt'), 'reference_input_sha256': sha256(inputs),
                   'object_mismatch_offsets': {'original': originals, comparison_label: comparison}, 'frames': results}
        if args.natural:
            summary.update(natural_checkpoint_sha256=sha256(state), native_select_delay=29,
                           natural_native_base=comparison_base, state_was_edited=False)
        else:
            summary.update(intervention_checkpoint_sha256=sha256(state),
                           intervention_addresses=[f'0x{0x200000 + i:06x}' for i in offsets])
        (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
        print(f"{len(results)} frame pairs; original mismatched pixels: {sum(x['original']['mismatched_pixels'] for x in results)}; "
              f"{comparison_label}: {sum(x[comparison_label]['mismatched_pixels'] for x in results)}")
        return 0
    except (ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(f'mame_hud_phase_probe: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
