#!/usr/bin/env python3
"""Compare aligned Scene 1 player work RAM for finite native/MAME inputs.

This compares selected RAM only, not full machine states or hardware. MAME is
booted afresh with a read-only telemetry patch; native and reference have
different boot/coin timelines. The one-frame input shift is empirical and
must not be extrapolated to other states without verification.
"""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from mame_opening_jump_compare import CONTROL, PATCH, P1, make_inputs, validate_experiment
from mame_reference import PIN, checked_inputs, driver_entries, sha256, validate_reference_archive
from mame_video_state_probe import compile_host
from play_ga2 import Guest, ROOT, default_exe

NATIVE_BASE = 1519
MAME_BASE = 4019
RAM_SIZE = 0x10000
DEFAULT_CASES = ('neutral', 'right', 'up', 'jump', 'attack')
CASES = DEFAULT_CASES + ('run-right', 'fight-right', 'jump-right', 'advance-fight', 'advance-jump')


def control_at(case, offset):
    """Inputs measured from first compared post-frame, offset zero."""
    if offset < 2:
        return 0
    if case == 'neutral':
        return 0
    if case == 'right':
        return 64 if offset < 202 else 0
    if case == 'up':
        return 32 if offset < 202 else 0
    if case == 'jump':
        return 2 if offset < 9 else 0
    if case == 'attack':
        return 1 if (offset - 2) % 30 < 3 and offset < 202 else 0
    if case == 'run-right':
        return 64 if offset < 1602 else 0
    if case == 'fight-right':
        return (64 | (1 if (offset - 2) % 30 < 3 else 0)) if offset < 1602 else 0
    if case == 'jump-right':
        return (64 | (2 if (offset - 2) % 120 < 7 else 0)) if offset < 1602 else 0
    if case == 'advance-fight':
        return 64 | (1 if (offset - 2) % 30 < 3 else 0)
    if case == 'advance-jump':
        return 64 | (2 if (offset - 2) % 120 < 7 else 0)
    raise ValueError('unknown case')


def timelines(case, frames, reference_start_shift=0, native_select_delay=0):
    if frames < 3 or not -1000 <= reference_start_shift <= 0 or not 0 <= native_select_delay <= 240:
        raise ValueError('need at least three frames, a start shift from -1000 to 0, and a selection delay from 0 to 240')
    base = make_inputs(CONTROL.read_text(encoding='ascii').splitlines())
    original = base['native-control']
    if any(original[f - 1] != (256, 0, 0, 0) for f in range(100, 110)):
        raise ValueError('unexpected native selection input')
    # Wait at character selection before the original confirmation. This shifts
    # later native inputs and the sampled baseline without directly editing RAM.
    native_base = NATIVE_BASE + native_select_delay
    native = (list(original[:99]) + [(0, 0, 0, 0)] * native_select_delay
              + list(original[99:NATIVE_BASE]) + [(0, 0, 0, 0)] * (frames - 1))
    mame = list(base['mame-control'][:MAME_BASE]) + ['0,0,0,0'] * (frames - 1)
    if reference_start_shift:
        for first, word in ((1801, 512), (1901, 256)):
            if any(mame[f - 1] != f'{word},0,0,0' for f in range(first, first + 10)):
                raise ValueError('unexpected reference coin/start inputs')
            for frame in range(first, first + 10):
                mame[frame - 1] = '0,0,0,0'
        for first, word in ((1801, 512), (1901, 256)):
            for frame in range(first + reference_start_shift, first + reference_start_shift + 10):
                if mame[frame - 1] != '0,0,0,0':
                    raise ValueError('shifted coin/start overlaps other inputs')
                mame[frame - 1] = f'{word},0,0,0'
    for offset in range(2, frames):
        word = control_at(case, offset)
        native[native_base + offset - 1] = (word, 0, 0, 0)
        mame[MAME_BASE + offset - 2] = f'{word},0,0,0'
    return native, mame


def analyze(native, mame, frames, native_base=NATIVE_BASE):
    if len(native) != frames * RAM_SIZE or len(mame) != frames * RAM_SIZE:
        raise ValueError('incomplete RAM trace')
    first = None
    mismatch_frames = []
    for offset in range(frames):
        a = native[offset * RAM_SIZE:(offset + 1) * RAM_SIZE]
        b = mame[offset * RAM_SIZE:(offset + 1) * RAM_SIZE]
        differences = [i for i in range(P1.start, P1.stop) if a[i] != b[i]]
        if differences:
            mismatch_frames.append(offset)
            if first is None:
                first = {'offset': offset, 'native_frame': native_base + offset,
                         'mame_frame': MAME_BASE + offset,
                         'p1_differences': [{'address': f'0x{0x200000+i:06x}', 'native': a[i], 'mame': b[i]} for i in differences],
                         'work_ram_differing_bytes': sum(x != y for x, y in zip(a, b))}
    # Slots 8 and 9 contain the first encountered enemy and its associated
    # object in this particular route; they are raw object indices, not a
    # general-purpose classification or a guarantee of enemy identity.
    all_slots = {}
    for offset in range(frames):
        frame = offset * RAM_SIZE
        for slot in range(255):
            if str(slot) in all_slots:
                continue
            start = frame + P1.start + slot * 0xa0
            if native[start:start + 0xa0] != mame[start:start + 0xa0]:
                all_slots[str(slot)] = offset
    first_slots = {str(slot): all_slots.get(str(slot)) for slot in (8, 9)}
    return {'baseline_p1_equal': native[P1] == mame[P1],
            'baseline_work_ram_differing_bytes': sum(x != y for x, y in zip(native[:RAM_SIZE], mame[:RAM_SIZE])),
            'p1_mismatch_count': len(mismatch_frames), 'p1_mismatch_offsets': mismatch_frames,
            'first_p1_difference': first, 'first_slot_mismatch_offsets': first_slots,
            'first_object_region_slot_mismatches': all_slots}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True, type=Path)
    p.add_argument('--experimental-source', required=True, type=Path)
    p.add_argument('--rom', required=True, type=Path)
    p.add_argument('--seed', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--frames', type=int, default=401)
    p.add_argument('--reference-start-shift', type=int, default=0, help='shift reference Coin and Start earlier (negative frames)')
    p.add_argument('--native-select-delay', type=int, default=0,
                   help='wait this many additional frames before native character selection (0–240)')
    p.add_argument('--cases', nargs='+', choices=CASES, default=DEFAULT_CASES)
    args = p.parse_args()
    try:
        clean, exp = args.source.resolve(), args.experimental_source.resolve()
        if clean == exp or args.frames < 3 or args.frames > 6001 or not 0 <= args.native_select_delay <= 240:
            raise ValueError('use separate cores, 3–6001 sampled frames and a 0–240 frame selection delay')
        validate_reference_archive(args.rom, driver_entries(clean))
        validate_experiment(exp)
        if args.rom.name != 'ga2j.zip' or len(args.seed.read_bytes()) != 128 or checked_inputs(CONTROL) != 4060:
            raise ValueError('invalid ROM, seed or control timeline')
        args.output.mkdir(parents=True, exist_ok=False)
        root = args.output.resolve()
        host = root / 'host'
        core_sha = compile_host(exp, host)
        result = {'source_commit': PIN, 'patch_sha256': sha256(PATCH), 'core_sha256': core_sha,
                  'host_sha256': sha256(ROOT / 'tools/mame_reference_host.c'), 'native_exe_sha256': sha256(args.exe),
                  'rom_sha256': sha256(args.rom), 'seed_sha256': sha256(args.seed),
                  'native_base': NATIVE_BASE + args.native_select_delay, 'mame_base': MAME_BASE, 'sample_frames': args.frames,
                  'reference_coin_start_shift': args.reference_start_shift, 'native_select_delay': args.native_select_delay,
                  'qualification': 'Selected object slots only; different boot and coin timelines, experimental one-frame phase shift, old reference core. No full-state/hardware equivalence.', 'cases': {}}
        for case in args.cases:
            native, mame = timelines(case, args.frames, args.reference_start_shift, args.native_select_delay)
            dest = root / case
            (dest / 'mame2003-plus/nvram').mkdir(parents=True)
            shutil.copyfile(args.seed, dest / 'mame2003-plus/nvram/ga2j.nv')
            ni, mi = dest / 'native-input.txt', dest / 'mame-input.txt'
            ni.write_text(''.join(f'{row[0] | 1024},0,0,0\n' for row in native), encoding='ascii')
            mi.write_text('\n'.join(mame) + '\n', encoding='ascii')
            checked_inputs(mi)
            env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
            native_base = NATIVE_BASE + args.native_select_delay
            env.update(GA2_RAM_DUMP=f'{native_base-1}:{native_base+args.frames-2}', GA2_RAM_DUMP_PATH=str(dest / 'native-ram.bin'))
            guest = Guest(args.seed.resolve(), args.exe.resolve(), environment=env)
            try:
                for row in native:
                    guest.step((row[0] | 1024, 0, 0, 0))
            finally:
                guest.close()
            env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_') and k not in ('SHOT_FROM','SAVE_FRAME','SAVE_STATE','LOAD_FRAME','LOAD_STATE')}
            env.update(GA2_MAME_RAM_DUMP=str(dest / 'mame-ram.bin'), GA2_MAME_RAM_FIRST=str(MAME_BASE), GA2_MAME_RAM_LAST=str(MAME_BASE + args.frames - 1), SHOT_FROM=str(MAME_BASE + args.frames + 1))
            with (dest / 'host.log').open('w', encoding='utf-8') as log:
                subprocess.run([str(host), str(args.rom.resolve()), str(dest), str(mi), str(len(mame)), '10000'], cwd=ROOT, env=env, stdout=log, stderr=log, check=True)
            nr, mr = (dest / 'native-ram.bin').read_bytes(), (dest / 'mame-ram.bin').read_bytes()
            analysis = analyze(nr, mr, args.frames, native_base)
            for name, data in (('native', nr), ('mame', mr)):
                samples = b''.join(data[i * RAM_SIZE + P1.start:i * RAM_SIZE + P1.stop] for i in range(args.frames))
                (dest / f'{name}.p1').write_bytes(samples)
                for slot in (8, 9):
                    start = P1.start + slot * 0xa0
                    objects = b''.join(data[i * RAM_SIZE + start:i * RAM_SIZE + start + 0xa0] for i in range(args.frames))
                    (dest / f'{name}.slot{slot}').write_bytes(objects)
                (dest / f'{name}.baseline.ram').write_bytes(data[:RAM_SIZE])
                # Preserve all 255 slot-shaped work-RAM blocks per post-frame
                # sample. Some may overlap non-object work data; no slot is
                # presumed active merely because these bytes are present.
                with (dest / f'{name}.objects.gz').open('wb') as compressed:
                    with gzip.GzipFile(filename='', mode='wb', fileobj=compressed, mtime=0) as stream:
                        for i in range(args.frames):
                            stream.write(data[i * RAM_SIZE + P1.start:i * RAM_SIZE + P1.start + 255 * 0xa0])
                if analysis['first_p1_difference']:
                    offset = analysis['first_p1_difference']['offset']
                    (dest / f'{name}.first-difference.ram').write_bytes(data[offset * RAM_SIZE:(offset + 1) * RAM_SIZE])
            result['cases'][case] = {'native_input_sha256': sha256(ni), 'mame_input_sha256': sha256(mi),
                                     'sample_sha256': {f'{name}.{part}': sha256(dest / f'{name}.{part}')
                                         for name in ('native', 'mame') for part in ('p1', 'slot8', 'slot9', 'baseline.ram', 'objects.gz')}, **analysis}
            print(case, 'first:', analysis['first_p1_difference'], 'mismatched frames:', analysis['p1_mismatch_count'], flush=True)
        (root / 'summary.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        return 0
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f'mame_opening_differential: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
