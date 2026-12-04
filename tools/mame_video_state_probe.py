#!/usr/bin/env python3
"""Compare a local experimental MAME System 32 state patch with boot replays.

The patch is for research, not a trusted reference or an upstream MAME fix.
The unmodified reference checkout is used to validate the ROM mapping. A second
checkout must contain exactly the checked-in experimental patch. A fresh output
folder retains every input, state, capture, log and provenance record.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from mame_reference import PIN, checked_inputs, driver_entries, sha256, validate_reference_archive

ROOT = Path(__file__).resolve().parent.parent
PATCH = ROOT / 'tools/reference-patches/mame2003-system32-video-state-experiment.patch'
HOST = ROOT / 'tools/mame_reference_host.c'
SCENE1 = ROOT / 'playtest-checkpoints/reference/mame2003-plus/scene1-jump-inputs.txt'
COMBAT = ROOT / 'playtest-checkpoints/reference/mame2003-plus/stage4-attempt/forward-inputs.txt'


def validate_experiment(source):
    head = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    status = subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=no'], text=True)
    diff = subprocess.check_output(['git', '-C', str(source), 'diff', '--binary', '--unified=0', '--', 'src/vidhrdw/segas32.c'])
    if head != PIN or status.splitlines() != [' M src/vidhrdw/segas32.c'] or diff != PATCH.read_bytes():
        raise ValueError('experimental checkout must be at the pinned commit with exactly the checked-in patch')


def compile_host(source, output):
    core = (source / 'mame2003_plus_libretro.so').resolve()
    if not core.is_file():
        raise ValueError(f'build the core first: {core}')
    subprocess.run(['cc', '-O2', '-Wall', '-Wextra', '-I' + str(source / 'src/libretro-common/include'),
                    str(HOST), str(core), '-Wl,-rpath,' + str(core.parent), '-o', str(output)], check=True)
    return sha256(core)


def host_run(host, rom, seed, root, name, inputs, frames, start, every, *, save=0, load=None, load_frame=0):
    dest = root / name
    (dest / 'mame2003-plus/nvram').mkdir(parents=True)
    shutil.copyfile(seed, dest / 'mame2003-plus/nvram/ga2j.nv')
    env = dict(os.environ)
    for key in ('SHOT_FROM', 'SAVE_FRAME', 'SAVE_STATE', 'LOAD_FRAME', 'LOAD_STATE',
                'GA2_MAME_RAM_DUMP', 'GA2_MAME_RAM_FIRST', 'GA2_MAME_RAM_LAST',
                'GA2_MAME_AUDIO_DUMP', 'GA2_MAME_AUDIO_INDEX', 'GA2_MAME_AUDIO_FIRST', 'GA2_MAME_AUDIO_LAST'):
        env.pop(key, None)
    env['SHOT_FROM'] = str(start)
    if save:
        env.update(SAVE_FRAME=str(save), SAVE_STATE=str((dest / 'mame.state').resolve()))
    if load:
        env.update(LOAD_FRAME=str(load_frame), LOAD_STATE=str(load.resolve()))
    with (dest / 'host.log').open('w', encoding='utf-8') as log:
        subprocess.run([str(host.resolve()), str(rom.resolve()), str(dest.resolve()), str(inputs.resolve()),
                        str(frames), str(every)], cwd=ROOT, env=env, stdout=log, stderr=log, check=True)
    return dest


def compare_frames(first, second, frames):
    mismatches = []
    for frame in frames:
        name = f'frame-{frame:06}.ppm'
        if (first / name).read_bytes() != (second / name).read_bytes():
            mismatches.append(frame)
    return mismatches


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True, type=Path, help='clean pinned MAME source with built core')
    p.add_argument('--experimental-source', required=True, type=Path, help='second checkout with exact checked-in patch and built core')
    p.add_argument('--rom', required=True, type=Path, help='validated local ga2j.zip for pinned core')
    p.add_argument('--seed', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--output', required=True, type=Path, help='new directory')
    args = p.parse_args()
    try:
        clean = args.source.resolve()
        exp = args.experimental_source.resolve()
        if clean == exp:
            raise ValueError('clean and experimental sources must be separate')
        validate_reference_archive(args.rom, driver_entries(clean))
        validate_experiment(exp)
        if args.rom.name != 'ga2j.zip' or len(args.seed.read_bytes()) != 128:
            raise ValueError('requires ga2j.zip and a 128-byte EEPROM seed')
        if checked_inputs(SCENE1) != 4060 or checked_inputs(COMBAT) != 22060:
            raise ValueError('unexpected saved input timelines')
        args.output.mkdir(parents=True, exist_ok=False)
        root = args.output.resolve()
        cut = root / 'combat-inputs-10000.txt'
        cut.write_text('\n'.join(COMBAT.read_text(encoding='ascii').splitlines()[:10000]) + '\n', encoding='ascii')
        clean_host, exp_host = root / 'clean-host', root / 'experimental-host'
        clean_hash = compile_host(clean, clean_host)
        exp_hash = compile_host(exp, exp_host)
        one = host_run(exp_host, args.rom, args.seed, root, 'scene1-original', SCENE1, 4060, 4000, 5, save=4000)
        two = host_run(exp_host, args.rom, args.seed, root, 'scene1-resumed', SCENE1, 4060, 4005, 5,
                       load=one / 'mame.state', load_frame=4000)
        three = host_run(exp_host, args.rom, args.seed, root, 'combat-original', cut, 10000, 6000, 50, save=6000)
        four = host_run(exp_host, args.rom, args.seed, root, 'combat-resumed', cut, 10000, 6050, 50,
                        load=three / 'mame.state', load_frame=6000, save=10000)
        five = host_run(exp_host, args.rom, args.seed, root, 'combat-end-original', cut, 10000, 10000, 10000, save=10000)
        six = host_run(clean_host, args.rom, args.seed, root, 'clean-reference', cut, 10000, 6000, 2000)
        checks = {
            'scene1_frames': {'count': 12, 'mismatched': compare_frames(one, two, range(4005, 4061, 5))},
            'combat_frames': {'count': 80, 'mismatched': compare_frames(three, four, range(6050, 10001, 50))},
            'patched_vs_clean_boot_frames': {'count': 3, 'mismatched': compare_frames(three, six, (6000, 8000, 10000))},
            'combat_final_state_identical': (five / 'mame.state').read_bytes() == (four / 'mame.state').read_bytes(),
        }
        result = {'source_commit': PIN, 'patch_sha256': sha256(PATCH), 'clean_core_sha256': clean_hash,
                  'experimental_core_sha256': exp_hash, 'rom_sha256': sha256(args.rom),
                  'eeprom_sha256': sha256(args.seed), 'scene1_input_sha256': sha256(SCENE1),
                  'combat_input_sha256': sha256(cut), 'scene1_state_sha256': sha256(one / 'mame.state'),
                  'combat_state_sha256': sha256(three / 'mame.state'),
                  'combat_final_original_sha256': sha256(five / 'mame.state'),
                  'combat_final_resumed_sha256': sha256(four / 'mame.state'),
                  'checks': checks,
                  'qualification': 'Experimental patched reference, finite samples; state equality covers only serialized data, not all emulator state or hardware.'}
        (root / 'summary.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(result, indent=2))
        return 1 if any(checks[k]['mismatched'] for k in ('scene1_frames', 'combat_frames', 'patched_vs_clean_boot_frames')) or not checks['combat_final_state_identical'] else 0
    except (ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(f'mame_video_state_probe: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
