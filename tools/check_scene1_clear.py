#!/usr/bin/env python3
"""Run the locked Scene 1 route and check the post-boss campfire or cave entrance."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from stress_native_play import ROOT, default_exe, execute, practice_clear_route, record_stop, save_png
from play_ga2 import PPM_HEADERS, PPM_HEADER_SIZE


CHECKPOINTS = {
    'campfire': (56601, '0f05390dc89c8f83eed7001baf02dfcb9656bfa6aecf830145ff5b85d20222ae'),
    'cave': (59501, '1629c39f336b5be0176062358ad6567e0fe9f7d44ce744a76843413be9bc57ec'),
}

CAVE_ROSTER_HASHES = {
    2: '719a7e98806c6824b5e01bb0ddbde1d0d5ace063556bd097e2729bb3d0ddd4ad',
    3: '07c5aed333c048bd5be0bae0a23f6e48dbbef9195dcf54bf477708344fa4ac38',
}


def roster_route(frames, slot):
    if slot == 0:
        return list(practice_clear_route(frames))
    # Allow the selector to settle before confirming an alternate portrait.
    masks = ([6144] * 160 + list(practice_clear_route(frames)))[:frames]
    direction = 32 if slot == 1 else 16
    for start in (155, 197) if slot == 3 else (155,):
        for frame in range(start, min(start + 7, frames)):
            masks[frame] = 6144 | direction
    return masks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--frames', type=int)
    parser.add_argument('--slot', type=int, choices=range(4), default=0,
                        help='0 = Stern; 1 = Trix; 2 = Dora; 3 = Goah')
    parser.add_argument('--checkpoint', choices=CHECKPOINTS, default='cave')
    parser.add_argument('--output', type=Path, default=ROOT / 'build/scene1-clear')
    parser.add_argument('--scene2-sha256', help='approved SHA-256 of the expected final RGB frame')
    args = parser.parse_args()
    frames, expected = CHECKPOINTS[args.checkpoint]
    if args.slot:
        frames += 160
        expected = CAVE_ROSTER_HASHES.get(args.slot) if args.checkpoint == 'cave' else None
    if args.frames is None:
        args.frames = frames
    expected = args.scene2_sha256 or (expected if args.frames == frames else None)
    if not 1 <= args.frames <= 100000:
        parser.error('--frames must be between 1 and 100000')
    try:
        args.output.mkdir(parents=True, exist_ok=True)
        for name in ("result.json", "final-frame.png"):
            (args.output / name).unlink(missing_ok=True)
        masks = roster_route(args.frames, args.slot)
        exe, eeprom = args.exe.resolve(), args.eeprom.resolve()
        result = execute(exe, eeprom, masks, args.frames - 1)
        if result.returncode:
            record_stop(exe, eeprom, args.output, args.slot, masks, result)
            return 1
        if result.stdout[:args.frames - 1] != b'\n' * (args.frames - 1):
            raise ValueError('Incomplete route acknowledgement stream')
        frame = result.stdout[args.frames - 1:]
        screenshot = args.output / 'final-frame.png'
        save_png(screenshot, frame)
        width = PPM_HEADERS[frame[:PPM_HEADER_SIZE]]
        digest = hashlib.sha256(frame[PPM_HEADER_SIZE:]).hexdigest()
        verified = bool(expected and width == 320 and digest == expected.lower())
        report = {'frames': args.frames, 'width': width, 'final_rgb_sha256': digest,
                  'slot': args.slot, 'checkpoint': args.checkpoint, 'checkpoint_verified': verified}
        (args.output / 'result.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(f'Final frame: {screenshot}; RGB SHA-256: {digest}')
        print(f'{args.checkpoint} checkpoint matched.' if verified else 'Expected checkpoint not verified; route is not a pass.')
        return 0 if verified else 1
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(2, f'Scene 1 check failed: {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
