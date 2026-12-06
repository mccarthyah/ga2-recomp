#!/usr/bin/env python3
"""Sample a naturally aligned combat replay against a clean pinned MAME core.

This is a finite RGB555 comparison, not full-state or hardware validation.
The local input and video phase alignment is empirical. Output must be new.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

from mame_hud_phase_probe import HEADER, compare_frames
from mame_opening_differential import timelines
from mame_reference import PIN, checked_inputs, driver_entries, sha256, validate_reference_archive
from mame_video_state_probe import compile_host, host_run
from play_ga2 import Guest, ROOT, default_exe

BASE = 1548
REFERENCE_BASE = 4019
FRAMES = 3001
CASES = ('advance-fight', 'advance-jump')
STATE = ROOT / 'playtest-checkpoints/reference/mame2003-plus/opening-differential/natural-alignment/native-baseline-1548.state'


def capture_native(exe, seed, state, rows, dest):
    dest.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
    env['GA2_LOAD_STATE'] = str(state)
    guest = Guest(seed, exe, environment=env)
    try:
        for i, row in enumerate(rows[BASE:]):
            offset = i + 1
            capture = offset >= 30 and (offset - 30) % 50 == 0
            pads = list(row)
            pads[0] = pads[0] & ~1024 if capture else pads[0] | 1024
            result = guest.step(pads)
            if capture:
                width, pixels = result
                if width != 320 or len(pixels) != 320 * 224 * 3:
                    raise ValueError('unexpected native frame dimensions')
                (dest / f'frame-{BASE + offset:06}.ppm').write_bytes(HEADER + pixels)
    finally:
        guest.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path, help='clean pinned and built MAME checkout')
    parser.add_argument('--rom', required=True, type=Path, help='validated historical ga2j.zip')
    parser.add_argument('--seed', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--output', required=True, type=Path, help='new output directory')
    args = parser.parse_args()
    try:
        source, rom, seed, exe = (p.resolve() for p in (args.source, args.rom, args.seed, args.exe))
        validate_reference_archive(rom, driver_entries(source))
        if rom.name != 'ga2j.zip' or len(seed.read_bytes()) != 128:
            raise ValueError('requires ga2j.zip and a 128-byte seed')
        args.output.mkdir(parents=True, exist_ok=False)
        out = args.output.resolve()
        host = out / 'reference-host'
        core_hash = compile_host(source, host)
        summary = {'source_commit': PIN, 'core_sha256': core_hash, 'rom_sha256': sha256(rom),
                   'seed_sha256': sha256(seed), 'native_exe_sha256': sha256(exe),
                   'native_checkpoint_sha256': sha256(STATE), 'cases': {}}
        for case in CASES:
            case_dir = out / case
            case_dir.mkdir()
            native, reference = timelines(case, FRAMES, -576, 29)
            native_input = case_dir / 'native-input.txt'
            native_input.write_text(''.join(','.join(map(str, row)) + '\n' for row in native), encoding='ascii')
            # One extra neutral frame is necessary for the last reference capture.
            reference_input = case_dir / 'mame-input.txt'
            reference_input.write_text('\n'.join(reference + ['0,0,0,0']) + '\n', encoding='ascii')
            checked_inputs(reference_input)
            reference_dir = host_run(host, rom, seed, case_dir, 'mame', reference_input,
                                     REFERENCE_BASE + FRAMES, REFERENCE_BASE + 31, 50)
            capture_native(exe, seed, STATE.resolve(), native, case_dir / 'native')
            results = []
            for offset in range(30, FRAMES, 50):
                native_frame = BASE + offset
                reference_frame = REFERENCE_BASE + offset + 1
                n = (case_dir / 'native' / f'frame-{native_frame:06}.ppm').read_bytes()
                r = (reference_dir / f'frame-{reference_frame:06}.ppm').read_bytes()
                results.append({'offset': offset, 'native_frame': native_frame, 'mame_frame': reference_frame,
                                **compare_frames(n, r)})
            summary['cases'][case] = {'native_input_sha256': sha256(native_input),
                                      'reference_input_sha256': sha256(reference_input), 'frames': results}
            print(f"{case}: {len(results)} pairs, {sum(x['mismatched_pixels'] for x in results)} RGB555 pixel mismatches", flush=True)
        (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
        return 0
    except (ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(f'mame_combat_video_probe: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
