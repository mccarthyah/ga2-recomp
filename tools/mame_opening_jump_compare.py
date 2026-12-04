#!/usr/bin/env python3
"""Paired native/MAME opening jumps with experimental, read-only RAM traces.

This is a finite Scene 1 diagnostic, not a Stage 4 or hardware comparison. MAME
starts from boot; no native state is imported. Only the P1 object bytes are
asserted equal, not all guest RAM or other emulator state. An additional run
shifts MAME's input by one frontend frame to align the observed game response.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from mame_reference import PIN, checked_inputs, driver_entries, sha256, validate_reference_archive
from mame_video_state_probe import compare_frames, compile_host
from play_ga2 import Guest, ROOT, default_exe

PATCH = ROOT / 'tools/reference-patches/mame2003-ga2-ram-telemetry-experiment.patch'
CONTROL = ROOT / 'playtest-checkpoints/reference/mame2003-plus/scene1-control-inputs.txt'
RAM_SIZE = 0x10000
P1 = slice(0xa0, 0x140)
NATIVE_BASE, MAME_BASE = 1500, 4000
START, END = 19, 100


def digest(data):
    return hashlib.sha256(data).hexdigest()


def make_inputs(control):
    """Build three MAME and two native inputs; frame numbers are 1-based."""
    if len(control) != 4060 or any(row != '0,0,0,0' for row in control[3999:]):
        raise ValueError('unexpected MAME control timeline')
    base = list(control) + ['0,0,0,0'] * 40
    native = [(256 if 100 <= frame < 110 else 0, 0, 0, 0) for frame in range(1, 1601)]
    result = {'mame-control': base, 'native-control': native}
    for name, first in (('mame-same', 4021), ('mame-shifted', 4020)):
        rows = base.copy()
        for frame in range(first, first + 7):
            rows[frame - 1] = '2,0,0,0'
        result[name] = rows
    jumping = native.copy()
    for frame in range(1521, 1528):
        jumping[frame - 1] = (2, 0, 0, 0)
    result['native-jump'] = jumping
    return result


def ram_frame(data, offset):
    start = offset * RAM_SIZE
    if offset < 0 or len(data) < start + RAM_SIZE:
        raise ValueError('truncated RAM trace')
    return data[start:start + RAM_SIZE]


def p1_samples(data):
    """Extract the 160-byte P1 object, once per compared frame."""
    if len(data) != 101 * RAM_SIZE:
        raise ValueError('RAM trace must contain 101 full frames')
    return b''.join(ram_frame(data, offset)[P1] for offset in range(START, END + 1))


def observed_jump_bit_offsets(data):
    """Offsets where RAM 0x20ac14 bit 0x20 is set in this experiment."""
    if len(data) != 101 * RAM_SIZE:
        raise ValueError('RAM trace must contain 101 full frames')
    return [offset for offset in range(START, END + 1) if ram_frame(data, offset)[0xac14] & 0x20]


def compare_p1(native, mame):
    if len(native) != 101 * RAM_SIZE or len(mame) != 101 * RAM_SIZE:
        raise ValueError('RAM trace must contain 101 full frames')
    differences = []
    for offset in range(START, END + 1):
        left, right = ram_frame(native, offset)[P1], ram_frame(mame, offset)[P1]
        if left != right:
            differences.append(offset)
    return differences


def validate_experiment(source):
    head = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    status = subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=no'], text=True)
    diff = subprocess.check_output(['git', '-C', str(source), 'diff', '--binary', '--unified=0', '--', 'src/mame2003/mame2003.c'])
    if head != PIN or status.splitlines() != [' M src/mame2003/mame2003.c'] or diff != PATCH.read_bytes():
        raise ValueError('experimental checkout must contain exactly the checked-in telemetry patch at the pinned commit')


def write_inputs(root, inputs):
    for name, rows in inputs.items():
        path = root / (name + '.txt')
        if name.startswith('mame'):
            path.write_text('\n'.join(rows) + '\n', encoding='ascii')
            checked_inputs(path)
        else:
            # 1024 suppresses rendering, not guest controls or practice locks.
            path.write_text(''.join(f'{p[0] | 1024},0,0,0\n' for p in rows), encoding='ascii')


def native_run(root, name, inputs, seed, exe):
    dest = root / name
    dest.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
    env.update(GA2_RAM_DUMP='1499:1599', GA2_RAM_DUMP_PATH=str(dest / 'ram.bin'),
               GA2_SAVE_STATE=str(dest / 'baseline.state'), GA2_SAVE_AFTER='1519')
    game = Guest(seed.resolve(), exe.resolve(), environment=env)
    try:
        for words in inputs:
            game.step((words[0] | 1024, 0, 0, 0))
    finally:
        game.close()
    return dest


def mame_run(root, name, host, rom, seed, input_path, trace):
    dest = root / name
    (dest / 'mame2003-plus/nvram').mkdir(parents=True)
    shutil.copyfile(seed, dest / 'mame2003-plus/nvram/ga2j.nv')
    env = dict(os.environ)
    for key in ('SHOT_FROM', 'SAVE_FRAME', 'SAVE_STATE', 'LOAD_FRAME', 'LOAD_STATE',
                'GA2_MAME_RAM_DUMP', 'GA2_MAME_RAM_FIRST', 'GA2_MAME_RAM_LAST',
                'GA2_MAME_AUDIO_DUMP', 'GA2_MAME_AUDIO_INDEX', 'GA2_MAME_AUDIO_FIRST', 'GA2_MAME_AUDIO_LAST'):
        env.pop(key, None)
    env['SHOT_FROM'] = '4000'
    if trace:
        env.update(GA2_MAME_RAM_DUMP=str(dest / 'ram.bin'), GA2_MAME_RAM_FIRST='4000', GA2_MAME_RAM_LAST='4100')
    with (dest / 'host.log').open('w', encoding='utf-8') as log:
        subprocess.run([str(host), str(rom.resolve()), str(dest), str(input_path), '4100', '5'],
                       cwd=ROOT, env=env, stdout=log, stderr=log, check=True)
    return dest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True, type=Path, help='clean pinned, built MAME checkout')
    p.add_argument('--experimental-source', required=True, type=Path, help='separate checkout with exact telemetry patch, built')
    p.add_argument('--rom', required=True, type=Path, help='local validated ga2j.zip')
    p.add_argument('--seed', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--output', required=True, type=Path, help='new output directory')
    args = p.parse_args()
    try:
        clean, exp = args.source.resolve(), args.experimental_source.resolve()
        if clean == exp:
            raise ValueError('clean and experimental sources must be separate')
        validate_reference_archive(args.rom, driver_entries(clean))
        validate_experiment(exp)
        if args.rom.name != 'ga2j.zip' or len(args.seed.read_bytes()) != 128 or checked_inputs(CONTROL) != 4060:
            raise ValueError('invalid ROM name, EEPROM seed or saved control timeline')
        args.output.mkdir(parents=True, exist_ok=False)
        root = args.output.resolve()
        inputs = make_inputs(CONTROL.read_text(encoding='ascii').splitlines())
        write_inputs(root, inputs)
        ch, eh = root / 'clean-host', root / 'experimental-host'
        clean_hash, exp_hash = compile_host(clean, ch), compile_host(exp, eh)
        nc = native_run(root, 'native-control', inputs['native-control'], args.seed, args.exe)
        nj = native_run(root, 'native-jump', inputs['native-jump'], args.seed, args.exe)
        mc = mame_run(root, 'mame-control', eh, args.rom, args.seed, root / 'mame-control.txt', True)
        ms = mame_run(root, 'mame-same', eh, args.rom, args.seed, root / 'mame-same.txt', True)
        ma = mame_run(root, 'mame-shifted', eh, args.rom, args.seed, root / 'mame-shifted.txt', True)
        clean_run = mame_run(root, 'mame-clean-shifted', ch, args.rom, args.seed, root / 'mame-shifted.txt', False)
        nr, jr = (nc / 'ram.bin').read_bytes(), (nj / 'ram.bin').read_bytes()
        cr, sr, ar = ((d / 'ram.bin').read_bytes() for d in (mc, ms, ma))
        base_n, base_m = ram_frame(jr, START), ram_frame(ar, START)
        samples = {'native-baseline.ram': base_n, 'mame-baseline.ram': base_m,
                   'native-control.p1': p1_samples(nr), 'native-jump.p1': p1_samples(jr),
                   'mame-control.p1': p1_samples(cr), 'mame-same.p1': p1_samples(sr),
                   'mame-shifted.p1': p1_samples(ar)}
        for name, data in (('native-jump', jr), ('mame-same', sr), ('mame-shifted', ar)):
            samples[name + '.ac14'] = bytes(ram_frame(data, offset)[0xac14] for offset in range(START, END + 1))
        for filename, data in samples.items():
            (root / filename).write_bytes(data)
        checks = {
            'baseline_p1_equal': base_n[P1] == base_m[P1],
            'baseline_work_ram_differing_bytes': sum(a != b for a, b in zip(base_n, base_m)),
            'baseline_p1_sha256': digest(base_n[P1]),
            'neutral_p1_mismatched_offsets': compare_p1(nr, cr),
            'same_frame_jump_p1_mismatched_offsets': compare_p1(jr, sr),
            'shifted_jump_p1_mismatched_offsets': compare_p1(jr, ar),
            'observed_ac14_bit20_offsets': {name: observed_jump_bit_offsets(data) for name, data in
                                           (('native-jump', jr), ('mame-same', sr), ('mame-shifted', ar))},
            'clean_vs_telemetry_rgb_mismatched_frames': compare_frames(clean_run, ma, range(4000, 4101, 5)),
        }
        result = {'source_commit': PIN, 'patch_sha256': sha256(PATCH), 'clean_core_sha256': clean_hash,
                  'experimental_core_sha256': exp_hash, 'host_sha256': sha256(ROOT / 'tools/mame_reference_host.c'),
                  'native_exe_sha256': sha256(args.exe), 'rom_sha256': sha256(args.rom), 'seed_sha256': sha256(args.seed),
                  'input_sha256': {name: sha256(root / (name + '.txt')) for name in inputs},
                  'sample_sha256': {name: digest(data) for name, data in samples.items()},
                  'sample_format': 'baseline RAM: 65536 bytes; P1: 82 consecutive 160-byte objects; ac14: 82 consecutive bytes, offsets 19..100',
                  'native_baseline_state_sha256': sha256(nj / 'baseline.state'),
                  'frame_alignment': {'native_base': NATIVE_BASE, 'mame_base': MAME_BASE, 'offset_first': START,
                                      'offset_last': END, 'native_jump_first': 1521,
                                      'mame_same_jump_first': 4021, 'mame_shifted_jump_first': 4020},
                  'checks': checks, 'qualification': 'Scene 1 only; P1 bytes do not prove complete state equality or hardware accuracy. One-frame adjustment is an observed harness alignment, not an established cause.'}
        (root / 'summary.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(result, indent=2))
        return int(not checks['baseline_p1_equal'] or bool(checks['neutral_p1_mismatched_offsets']) or
                   not checks['same_frame_jump_p1_mismatched_offsets'] or bool(checks['shifted_jump_p1_mismatched_offsets']) or
                   checks['observed_ac14_bit20_offsets'] != {'native-jump': list(range(21, 28)),
                                                              'mame-same': list(range(22, 29)),
                                                              'mame-shifted': list(range(21, 28))} or
                   bool(checks['clean_vs_telemetry_rgb_mismatched_frames']))
    except (ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(f'mame_opening_jump_compare: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
