#!/usr/bin/env python3
"""Compare frame-aligned MAME audio after a GA2 experimental-state reload.

A clean reference and a separately patched video+sound core (optionally with
the PCM enable-key patch) are booted from fresh NVRAM. The host writes raw little-endian stereo samples and per-frame
sample counts only when explicitly requested. Captures are finite diagnostic
data, not evidence of hardware audio accuracy or full save-state coverage.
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
from mame_video_state_probe import compile_host
from mame_waterfall_state_probe import INPUTS, SOUND, VIDEO, validate_combined

ROOT = Path(__file__).resolve().parent.parent
HOST = ROOT / 'tools/mame_reference_host.c'
PCM_PATCH = ROOT / 'tools/reference-patches/mame2003-rf5c68-enable-state-experiment.patch'
SAVE_FRAME = 18000
FIRST, LAST = 18001, 18500


def read_audio(pcm_path, index_path, first, last):
    """Split interleaved signed-16 stereo PCM by validated frame counts."""
    data = pcm_path.read_bytes()
    lines = index_path.read_text(encoding='ascii').splitlines()
    if len(lines) != last - first + 1:
        raise ValueError('unexpected audio index length')
    blocks, pos = [], 0
    for frame, line in enumerate(lines, first):
        words = line.split()
        if len(words) != 2 or not all(word.isdecimal() for word in words) or int(words[0]) != frame:
            raise ValueError('invalid audio frame index')
        count = int(words[1])
        end = pos + count * 4
        if end > len(data):
            raise ValueError('audio index exceeds PCM data')
        blocks.append(data[pos:end])
        pos = end
    if pos != len(data):
        raise ValueError('unindexed PCM data')
    return blocks


def compare_blocks(first, second, start):
    if len(first) != len(second):
        raise ValueError('audio block counts differ')
    return [start + i for i, (a, b) in enumerate(zip(first, second)) if a != b]


def host_run_audio(host, rom, seed, root, name, inputs, *, save=False, load=None):
    dest = root / name
    (dest / 'mame2003-plus/nvram').mkdir(parents=True)
    shutil.copyfile(seed, dest / 'mame2003-plus/nvram/ga2j.nv')
    env = dict(os.environ)
    for key in ('SHOT_FROM', 'SAVE_FRAME', 'SAVE_STATE', 'LOAD_FRAME', 'LOAD_STATE',
                'GA2_MAME_RAM_DUMP', 'GA2_MAME_RAM_FIRST', 'GA2_MAME_RAM_LAST',
                'GA2_MAME_AUDIO_DUMP', 'GA2_MAME_AUDIO_INDEX', 'GA2_MAME_AUDIO_FIRST', 'GA2_MAME_AUDIO_LAST'):
        env.pop(key, None)
    env.update(SHOT_FROM=str(LAST), GA2_MAME_AUDIO_DUMP=str(dest / 'audio.pcm'),
               GA2_MAME_AUDIO_INDEX=str(dest / 'audio.index'), GA2_MAME_AUDIO_FIRST=str(FIRST),
               GA2_MAME_AUDIO_LAST=str(LAST))
    if save:
        env.update(SAVE_FRAME=str(SAVE_FRAME), SAVE_STATE=str(dest / 'mame.state'))
    if load:
        env.update(LOAD_FRAME=str(SAVE_FRAME), LOAD_STATE=str(load.resolve()))
    with (dest / 'host.log').open('w', encoding='utf-8') as log:
        subprocess.run([str(host), str(rom.resolve()), str(dest), str(inputs.resolve()),
                        str(LAST), str(LAST)], cwd=ROOT, env=env, stdout=log, stderr=log, check=True)
    return dest


def audio_summary(blocks):
    data = b''.join(blocks)
    return {'pcm_sha256': hashlib.sha256(data).hexdigest(), 'stereo_samples': len(data) // 4,
            'nonzero_bytes': sum(byte != 0 for byte in data),
            'min_samples_per_frame': min(len(block) // 4 for block in blocks),
            'max_samples_per_frame': max(len(block) // 4 for block in blocks)}


def validate_audio_fixed(source):
    head = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    status = subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=no'], text=True)
    expected = [' M src/drivers/segas32.c', ' M src/sound/rf5c68.c', ' M src/vidhrdw/segas32.c']
    if head != PIN or status.splitlines() != expected:
        raise ValueError('audio-fixed source must contain exactly the three experimental patches')
    for path, patch in (('src/drivers/segas32.c', SOUND), ('src/vidhrdw/segas32.c', VIDEO),
                        ('src/sound/rf5c68.c', PCM_PATCH)):
        diff = subprocess.check_output(['git', '-C', str(source), 'diff', '--binary', '--unified=0', '--', path])
        if diff != patch.read_bytes():
            raise ValueError(f'audio-fixed source does not match {patch.name}')


def main():
    global SAVE_FRAME, FIRST, LAST
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True, type=Path, help='clean pinned built MAME source')
    p.add_argument('--experimental-source', required=True, type=Path, help='separate built checkout with video and sound patches')
    p.add_argument('--pcm-fix', action='store_true', help='require the additional RF5C68 enable-key patch')
    p.add_argument('--rom', required=True, type=Path, help='validated local ga2j.zip')
    p.add_argument('--seed', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--inputs', type=Path, default=INPUTS, help='complete input timeline from boot')
    p.add_argument('--save-frame', type=int, default=18000)
    p.add_argument('--capture-frames', type=int, default=500)
    p.add_argument('--output', required=True, type=Path, help='new output directory')
    args = p.parse_args()
    try:
        clean, exp = args.source.resolve(), args.experimental_source.resolve()
        if clean == exp:
            raise ValueError('clean and experimental source must be separate')
        validate_reference_archive(args.rom, driver_entries(clean))
        (validate_audio_fixed if args.pcm_fix else validate_combined)(exp)
        SAVE_FRAME, FIRST = args.save_frame, args.save_frame + 1
        LAST = args.save_frame + args.capture_frames
        if (args.rom.name != 'ga2j.zip' or len(args.seed.read_bytes()) != 128 or
                SAVE_FRAME < 1 or not 1 <= args.capture_frames <= 5000 or checked_inputs(args.inputs) < LAST):
            raise ValueError('invalid ROM name, EEPROM seed, input timeline or frame range')
        args.output.mkdir(parents=True, exist_ok=False)
        root = args.output.resolve()
        ch, eh = root / 'clean-host', root / 'experimental-host'
        clean_hash, exp_hash = compile_host(clean, ch), compile_host(exp, eh)
        boot = host_run_audio(eh, args.rom, args.seed, root, 'experimental-save', args.inputs, save=True)
        resumed = host_run_audio(eh, args.rom, args.seed, root, 'experimental-resume', args.inputs, load=boot / 'mame.state')
        no_save = host_run_audio(eh, args.rom, args.seed, root, 'experimental-no-save', args.inputs)
        original = host_run_audio(ch, args.rom, args.seed, root, 'clean-boot', args.inputs)
        captures = {name: read_audio(dest / 'audio.pcm', dest / 'audio.index', FIRST, LAST) for name, dest in
                    (('save', boot), ('resume', resumed), ('no_save', no_save), ('clean', original))}
        checks = {
            'save_vs_resume_mismatched_frames': compare_blocks(captures['save'], captures['resume'], FIRST),
            'save_vs_no_save_mismatched_frames': compare_blocks(captures['save'], captures['no_save'], FIRST),
            'clean_vs_patched_mismatched_frames': compare_blocks(captures['clean'], captures['save'], FIRST),
        }
        images = {name: sha256(dest / f'frame-{LAST:06d}.ppm') for name, dest in
                  (('save', boot), ('resume', resumed), ('no_save', no_save), ('clean', original))}
        result = {'source_commit': PIN, 'clean_core_sha256': clean_hash, 'experimental_core_sha256': exp_hash,
                  'video_patch_sha256': sha256(VIDEO), 'sound_patch_sha256': sha256(SOUND),
                  'pcm_patch_sha256': sha256(PCM_PATCH) if args.pcm_fix else None, 'host_sha256': sha256(HOST),
                  'rom_sha256': sha256(args.rom), 'eeprom_sha256': sha256(args.seed), 'input_sha256': sha256(args.inputs),
                  'state_sha256': sha256(boot / 'mame.state'), 'frames': {'save': SAVE_FRAME, 'first': FIRST, 'last': LAST},
                  'format': 'signed 16-bit little-endian interleaved stereo; index gives sample frames per emulated frame',
                  'captures': {name: audio_summary(blocks) for name, blocks in captures.items()},
                  'endpoint_ppm_sha256': images, 'checks': checks,
                  'qualification': 'Experimental GA2 path only; raw callback samples, not verified hardware audio or full save-state coverage.'}
        (root / 'summary.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(result, indent=2))
        # Differences are the measured result, not a tool failure. Empty captures are not a valid experiment.
        return int(any(not entry['stereo_samples'] for entry in result['captures'].values()))
    except (ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(f'mame_audio_state_probe: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
