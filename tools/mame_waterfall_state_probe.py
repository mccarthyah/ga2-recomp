#!/usr/bin/env python3
"""Reproduce the GA2 waterfall reload crash and a separate sound-bank experiment.

The sound-bank change is experimental and GA2-specific, not a complete MAME
save-state fix. A SIGSEGV is deliberately triggered in the video-only build;
core dumps are disabled. No ROM or core binaries are saved into the repository.
"""
import argparse
import json
from pathlib import Path
import resource
import signal
import subprocess
import sys
import zipfile

from mame_reference import PIN, checked_inputs, driver_entries, sha256, validate_reference_archive
from mame_video_state_probe import compare_frames, compile_host, host_run, validate_experiment

ROOT = Path(__file__).resolve().parent.parent
VIDEO = ROOT / 'tools/reference-patches/mame2003-system32-video-state-experiment.patch'
SOUND = ROOT / 'tools/reference-patches/mame2003-ga2-sound-bank-state-experiment.patch'
INPUTS = ROOT / 'playtest-checkpoints/reference/mame2003-plus/waterfall-attempt/inputs.txt'


def validate_combined(source):
    head = subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD'], text=True).strip()
    status = subprocess.check_output(['git', '-C', str(source), 'status', '--porcelain', '--untracked-files=no'], text=True)
    expected = [' M src/drivers/segas32.c', ' M src/vidhrdw/segas32.c']
    if head != PIN or status.splitlines() != expected:
        raise ValueError('combined source must have exactly the two checked-in experimental patches')
    for path, patch in (('src/drivers/segas32.c', SOUND), ('src/vidhrdw/segas32.c', VIDEO)):
        diff = subprocess.check_output(['git', '-C', str(source), 'diff', '--binary', '--unified=0', '--', path])
        if diff != patch.read_bytes():
            raise ValueError(f'combined source does not match {patch.name}')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', required=True, type=Path, help='clean pinned MAME checkout with built core')
    p.add_argument('--video-source', required=True, type=Path, help='checkout with only video patch and built core')
    p.add_argument('--combined-source', required=True, type=Path, help='checkout with video and sound patches and built core')
    p.add_argument('--rom', required=True, type=Path)
    p.add_argument('--seed', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--output', required=True, type=Path, help='new output directory')
    args = p.parse_args()
    try:
        if not sys.platform.startswith('linux'):
            raise ValueError('this deliberate SIGSEGV reproduction requires Linux')
        clean, video, combined = (p.resolve() for p in (args.source, args.video_source, args.combined_source))
        if len({clean, video, combined}) != 3:
            raise ValueError('the three source checkouts must be separate')
        validate_reference_archive(args.rom, driver_entries(clean))
        validate_experiment(video)
        validate_combined(combined)
        if args.rom.name != 'ga2j.zip' or len(args.seed.read_bytes()) != 128 or checked_inputs(INPUTS) != 20000:
            raise ValueError('invalid reference ROM, EEPROM or input timeline')
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        args.output.mkdir(parents=True, exist_ok=False)
        root = args.output.resolve()
        clean_host, video_host, both_host = (root / name for name in ('clean-host', 'video-host', 'combined-host'))
        hashes = {name: compile_host(src, host) for name, src, host in
                  (('clean', clean, clean_host), ('video', video, video_host), ('video_and_sound', combined, both_host))}
        rom, seed = args.rom.resolve(), args.seed.resolve()
        video_boot = host_run(video_host, rom, seed, root, 'video-original', INPUTS, 20000, 18200, 200, save=18000)
        try:
            host_run(video_host, rom, seed, root, 'video-resumed', INPUTS, 20000, 18200, 200,
                     load=video_boot / 'mame.state', load_frame=18000)
            crash = 0
        except subprocess.CalledProcessError as exc:
            crash = exc.returncode
        if crash != -signal.SIGSEGV:
            raise ValueError(f'expected video-only SIGSEGV, got exit {crash}')
        both_boot = host_run(both_host, rom, seed, root, 'combined-original', INPUTS, 20000, 18200, 200, save=18000)
        both_resume = host_run(both_host, rom, seed, root, 'combined-resumed', INPUTS, 20000, 18200, 200,
                               load=both_boot / 'mame.state', load_frame=18000, save=20000)
        both_final = host_run(both_host, rom, seed, root, 'combined-final', INPUTS, 20000, 20000, 20000, save=20000)
        clean_boot = host_run(clean_host, rom, seed, root, 'clean-original', INPUTS, 20000, 18200, 200)
        checks = {
            'video_only_resumed_exit': crash,
            'combined_resume_rgb_mismatched_frames': compare_frames(both_boot, both_resume, range(18200, 20001, 200)),
            'clean_vs_combined_rgb_mismatched_frames': compare_frames(clean_boot, both_boot, range(18200, 20001, 200)),
            'final_serialized_states_equal': (both_final / 'mame.state').read_bytes() == (both_resume / 'mame.state').read_bytes(),
        }
        result = {'source_commit': PIN, 'core_sha256': hashes, 'video_patch_sha256': sha256(VIDEO),
                  'sound_patch_sha256': sha256(SOUND), 'host_sha256': sha256(ROOT / 'tools/mame_reference_host.c'),
                  'rom_sha256': sha256(rom), 'eeprom_sha256': sha256(seed), 'input_sha256': sha256(INPUTS),
                  'video_18000_state_sha256': sha256(video_boot / 'mame.state'),
                  'combined_18000_state_sha256': sha256(both_boot / 'mame.state'),
                  'combined_final_original_sha256': sha256(both_final / 'mame.state'),
                  'combined_final_resumed_sha256': sha256(both_resume / 'mame.state'),
                  'checks': checks,
                  'qualification': 'One GA2 scene and input only; sampled RGB and serialized equality do not prove sound correctness, full state coverage, other games or hardware accuracy.'}
        (root / 'summary.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(result, indent=2))
        return int(bool(checks['combined_resume_rgb_mismatched_frames']) or
                   bool(checks['clean_vs_combined_rgb_mismatched_frames']) or not checks['final_serialized_states_equal'])
    except (ValueError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        print(f'mame_waterfall_state_probe: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
