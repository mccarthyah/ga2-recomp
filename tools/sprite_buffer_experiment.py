#!/usr/bin/env python3
"""Compare a disposable buffered-sprite prototype with an existing clean combat probe.

Diagnostic only: compare both the original video pairing and a pairing one
native frame later. This is not a global guest timing correction.
"""
import argparse
import json
import os
from pathlib import Path

from mame_combat_video_probe import BASE, CASES, FRAMES, STATE
from mame_hud_phase_probe import HEADER, compare_frames
from mame_opening_differential import timelines
from mame_reference import sha256
from play_ga2 import Guest, ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clean-video', type=Path, required=True, help='output of mame_combat_video_probe.py')
    parser.add_argument('--exe', type=Path, required=True, help='disposable patched native executable')
    parser.add_argument('--output', type=Path, required=True, help='new output directory')
    parser.add_argument('--seed', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    clean = args.clean_video.resolve()
    summary = {'prototype_exe_sha256': sha256(args.exe), 'native_checkpoint_sha256': sha256(STATE),
               'clean_video_summary_sha256': sha256(clean / 'summary.json'), 'cases': {}}
    for case in CASES:
        out = args.output / case
        out.mkdir()
        rows, _ = timelines(case, FRAMES, -576, 29)
        env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
        env['GA2_LOAD_STATE'] = str(STATE)
        guest = Guest(args.seed.resolve(), args.exe.resolve(), environment=env)
        try:
            for i, row in enumerate(rows[BASE:]):
                offset = i + 1
                capture = offset >= 30 and (offset - 30) % 50 in (0, 1)
                pads = list(row)
                pads[0] = pads[0] & ~1024 if capture else pads[0] | 1024
                result = guest.step(pads)
                if capture:
                    width, pixels = result
                    if width != 320 or len(pixels) != 320 * 224 * 3:
                        raise ValueError('unexpected frame dimensions')
                    (out / f'frame-{BASE + offset:06}.ppm').write_bytes(HEADER + pixels)
        finally:
            guest.close()
        samples = []
        for offset in range(30, FRAMES, 50):
            ref = (clean / case / 'mame' / f'frame-{4020 + offset:06}.ppm').read_bytes()
            old = (clean / case / 'native' / f'frame-{BASE + offset:06}.ppm').read_bytes()
            same = (out / f'frame-{BASE + offset:06}.ppm').read_bytes()
            new = (out / f'frame-{BASE + offset + 1:06}.ppm').read_bytes()
            samples.append({'offset': offset, 'old_frame': BASE + offset, 'prototype_frame': BASE + offset + 1,
                            'reference_frame': 4020 + offset, 'old': compare_frames(old, ref),
                            'prototype_same_phase': compare_frames(same, ref),
                            'prototype': compare_frames(new, ref)})
        summary['cases'][case] = samples
        print(case, 'old', sum(x['old']['mismatched_pixels'] for x in samples),
              'prototype same phase', sum(x['prototype_same_phase']['mismatched_pixels'] for x in samples),
              'prototype next phase', sum(x['prototype']['mismatched_pixels'] for x in samples), flush=True)
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')


if __name__ == '__main__':
    main()
