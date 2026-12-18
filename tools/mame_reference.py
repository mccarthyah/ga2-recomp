#!/usr/bin/env python3
"""Prepare and run a pinned MAME 2003-Plus reference without bundling ROMs.

This is a headless, frame-input smoke harness, not a native-state converter.
Only low arcade input bits are supported: practice locks, native render flags,
service/test switches and cross-emulator save states are intentionally rejected.
Experimental MAME state reload has failed RGB equivalence and is not a trusted
reference checkpoint; boot replays are required for comparison evidence.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

from ga2_rom import MANIFEST, read_chips

ROOT = Path(__file__).resolve().parent.parent
PIN = 'a4df20aee7e101304ee094c75a6fdf0c19782f65'


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def checked_inputs(path):
    """Check all four-pad words before starting the emulator or creating output."""
    count = 0
    with path.open(encoding='ascii') as f:
        for count, line in enumerate(f, 1):
            words = line.strip().split(',')
            if len(words) != 4 or any(not re.fullmatch(r'\d+', word) for word in words):
                raise ValueError(f'line {count}: expected exactly four decimal pad words')
            if any(int(word) & ~0x3f7 for word in words):
                raise ValueError(f'line {count}: unsupported flag (including native practice or render flags)')
    if count == 0:
        raise ValueError('input file is empty')
    return count


def driver_entries(source):
    revision = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    dirty = subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=no'], text=True)
    if revision != PIN or dirty:
        raise ValueError(f'reference source must be clean and at {PIN}, got {revision}')
    driver = (source / 'src/drivers/segas32.c').read_text(encoding='utf-8')
    ga2j = driver.split('ROM_START( ga2j )', 1)[1].split('ROM_END', 1)[0]
    entries = re.findall(r'ROM_LOAD\w*\(\s*"([^"]+)"[^\n]*SHA1\(([0-9a-f]+)\)', ga2j)
    if len(entries) != 19 or len(dict(entries)) != 19:
        raise ValueError('unexpected historical driver ROM list')
    return entries


def validate_reference_archive(path, entries):
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != 19 or set(names) != {name for name, _ in entries}:
            raise ValueError('historical ROM archive must contain exactly the 19 expected filenames')
        for name, digest in entries:
            if hashlib.sha1(archive.read(name)).hexdigest() != digest:
                raise ValueError(f'{name}: SHA-1 mismatch')


def prepare(source, rom, output):
    entries = driver_entries(source)
    chips = read_chips(rom, MANIFEST['chips'])
    byhash = {hashlib.sha1(data).hexdigest(): data for data in chips.values()}
    if len(entries) != 19 or len(byhash) != 19 or set(byhash) != {h for _, h in entries}:
        raise ValueError('the pinned driver and the supported ROM set do not have the same 19 chip SHA-1s')
    if output.name != 'ga2j.zip':
        raise ValueError('the old core selects this driver only from a file named ga2j.zip')
    if output.exists():
        raise ValueError('refusing to overwrite the ROM archive')
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, digest in entries:
            archive.writestr(name, byhash[digest])
    print(f'{output}: mapped all 19 validated chips by SHA-1; ROM data remains local')


def run(source, rom, seed, inputs, output, every, start, load_state=None, load_frame=0, save_frame=0):
    if not (source / 'mame2003_plus_libretro.so').is_file():
        raise ValueError('build the pinned MAME 2003-Plus core first')
    if rom.name != 'ga2j.zip' or len(seed.read_bytes()) != 128:
        raise ValueError('requires ga2j.zip and a 128-byte EEPROM seed')
    validate_reference_archive(rom, driver_entries(source))
    count = checked_inputs(inputs)
    if every < 1 or not 1 <= start <= count or ((start + every - 1) // every) * every > count:
        raise ValueError('capture settings must select at least one frame in the run')
    if bool(load_state) != bool(load_frame) or not 0 <= load_frame < count:
        raise ValueError('load state and a frame inside the input timeline must be provided together')
    if load_state and (not load_state.is_file() or start <= load_frame):
        raise ValueError('load state must exist and capture must start after the loaded frame')
    if save_frame and not load_frame < save_frame <= count:
        raise ValueError('save frame must follow the loaded frame and be inside the input timeline')
    if output.exists():
        raise ValueError('output already exists; use a fresh directory to avoid stale NVRAM and evidence')
    output.mkdir(parents=True)
    nvram = output / 'mame2003-plus/nvram'
    nvram.mkdir(parents=True)
    shutil.copyfile(seed, nvram / 'ga2j.nv')
    executable = output / 'reference-host'
    core = (source / 'mame2003_plus_libretro.so').resolve()
    subprocess.run(['cc', '-O2', '-Wall', '-Wextra', '-I' + str(source / 'src/libretro-common/include'),
                    str(ROOT / 'tools/mame_reference_host.c'), str(core),
                    '-Wl,-rpath,' + str(core.parent), '-o', str(executable)], check=True)
    metadata = {'source_commit': PIN, 'core_sha256': sha256(core), 'rom_sha256': sha256(rom),
                'seed_sha256': sha256(seed), 'input_sha256': sha256(inputs), 'frames': count,
                'capture_from': start, 'capture_every': every, 'game': 'ga2j',
                'note': 'MAME 2003-Plus uses a historical driver name and reports imperfect video; no native state loaded.'}
    env = dict(os.environ, SHOT_FROM=str(start))
    # Clear inherited host controls: only explicit arguments may alter a reference run.
    for key in ('LOAD_FRAME', 'LOAD_STATE', 'SAVE_FRAME', 'SAVE_STATE',
                'GA2_MAME_RAM_DUMP', 'GA2_MAME_RAM_FIRST', 'GA2_MAME_RAM_LAST',
                'GA2_MAME_AUDIO_DUMP', 'GA2_MAME_AUDIO_INDEX', 'GA2_MAME_AUDIO_FIRST', 'GA2_MAME_AUDIO_LAST'):
        env.pop(key, None)
    if load_state:
        print('WARNING: experimental MAME state reload failed RGB equivalence; do not use as matched reference evidence.', file=sys.stderr)
        env.update(LOAD_FRAME=str(load_frame), LOAD_STATE=str(load_state.resolve()))
        metadata.update(load_frame=load_frame, load_state_sha256=sha256(load_state),
                        state_reload_warning='Experimental; known RGB mismatch versus uninterrupted playback.')
    if save_frame:
        env.update(SAVE_FRAME=str(save_frame), SAVE_STATE=str((output / 'mame.state').resolve()))
        metadata['save_frame'] = save_frame
    (output / 'run.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    subprocess.run([str(executable.resolve()), str(rom.resolve()), str(output.resolve()),
                    str(inputs.resolve()), str(count), str(every)], env=env, check=True, cwd=ROOT)
    print(f'{output}: ran {count} MAME frames; metadata in run.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('prepare', help='remap the validated local archive to the historical driver filenames')
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--rom', type=Path, default=ROOT / 'ga2.zip')
    p.add_argument('--output', type=Path, required=True)
    p = sub.add_parser('run', help='run an exact four-pad input file from a fresh boot')
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--rom', type=Path, required=True)
    p.add_argument('--seed', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--inputs', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--capture-every', type=int, default=1000)
    p.add_argument('--capture-from', type=int, default=1)
    p.add_argument('--load-state', type=Path, help='EXPERIMENTAL MAME-only state; reload is known to fail RGB equivalence')
    p.add_argument('--load-frame', type=int, default=0, help='absolute frame represented by --load-state (caller assertion)')
    p.add_argument('--save-frame', type=int, default=0, help='experimental: write output/mame.state after this frame')
    args = parser.parse_args()
    try:
        if args.command == 'prepare':
            prepare(args.source.resolve(), args.rom, args.output)
        else:
            run(args.source.resolve(), args.rom, args.seed, args.inputs, args.output, args.capture_every, args.capture_from,
                args.load_state, args.load_frame, args.save_frame)
    except (ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as error:
        print(f'mame_reference: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
