#!/usr/bin/env python3
"""Run the locked Scene 1 route and check the post-boss campfire or cave entrance."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from stress_native_play import ROOT, default_exe, execute, practice_clear_route, record_stop, save_png
from stress_native_play import PLAYER_CLEAR_FRAMES, player_clear_route, player_magic_route
from play_ga2 import PPM_HEADERS, PPM_HEADER_SIZE


CHECKPOINTS = {
    'campfire': (56601, '0f05390dc89c8f83eed7001baf02dfcb9656bfa6aecf830145ff5b85d20222ae'),
    'cave': (59501, '1629c39f336b5be0176062358ad6567e0fe9f7d44ce744a76843413be9bc57ec'),
}

CAVE_ROSTER_HASHES = {
    1: '53b03a7e3e8e33840a6b72d347e3edc56867818adc8ed89e8fdf54448708e37a',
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
    if slot == 1:
        # Sweep lanes and turn back for enemies left behind at the statue.
        for i in range(24161, min(frames, 39001)):
            j = i - 24161
            phase = j % 600
            move = 64
            if j < 10000:
                move = 16 if phase < 50 else 32 if 300 <= phase < 350 else 128 if 450 <= phase < 550 else 64
            action = 4 if j % 247 < 8 else 2 if j % 43 < 6 else 1 if j % 17 < 8 else 0
            masks[i] = 6144 | move | action
        # Fight the cart boss, take the background exit, and close on the orange boss.
        for i in range(39001, frames):
            j = i - 39001
            phase = j % 640
            if j < 18000:
                move = 128 if phase < 30 else 64 if 315 <= phase < 345 else 0
            elif j < 21000:
                move = 32
            elif i <= 80000:
                move = 64 if phase < 200 else 128 if 315 <= phase < 335 else 0
            else:
                move = 128 if phase < 48 else 64 if 315 <= phase < 340 else 0
            masks[i] = 6144 | move | (4 if j % 330 < 8 else 1 if j % 20 < 8 else 0)
    return masks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--frames', type=int)
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument('--magic-first', action='store_true', help='verify Stern at the Scene 2 title card')
    variants.add_argument('--player-opening', action='store_true', help='verify Stern’s shorter player-assisted route')
    variants.add_argument('--forward-jumps', action='store_true', help='verify Stern’s alternate cave route')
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
        if args.slot == 1 and args.checkpoint == 'cave':
            frames = 98001
    if args.magic_first:
        if args.slot != 0 or args.checkpoint != 'cave':
            parser.error('--magic-first is only verified for Stern at the Scene 2 title card')
        frames = PLAYER_CLEAR_FRAMES
        expected = '050d710f62068a5f6a01ad8ffb56736f5702fcda52279f2ef6dc3559abf2f19a'
        args.checkpoint = 'scene2-title'
    if args.player_opening:
        if args.slot != 0 or args.checkpoint != 'cave':
            parser.error('--player-opening is only verified for Stern at the cave')
        frames = PLAYER_CLEAR_FRAMES
        expected = '716d5c5c7d330642bfebacd49ac5d600f18f688695286fc00210ba604ae5ed68'
    if args.forward_jumps:
        if args.slot != 0 or args.checkpoint != 'cave':
            parser.error('--forward-jumps is only verified for Stern at the cave')
        expected = '5aab2eff4f53a2cec88e0587e956f0dd6e5dccc569d72f16458d3d1014660923'
    if args.frames is None:
        args.frames = frames
    expected = args.scene2_sha256 or (expected if args.frames == frames else None)
    if not 1 <= args.frames <= 100000:
        parser.error('--frames must be between 1 and 100000')
    try:
        args.output.mkdir(parents=True, exist_ok=True)
        for name in ("result.json", "final-frame.png"):
            (args.output / name).unlink(missing_ok=True)
        masks = (list(practice_clear_route(args.frames, forward_jumps=True)) if args.forward_jumps
                 else roster_route(args.frames, args.slot))
        if args.player_opening:
            masks = list(player_clear_route(args.frames))
        if args.magic_first:
            masks = list(player_magic_route(args.frames))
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
