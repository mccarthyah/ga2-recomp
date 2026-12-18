#!/usr/bin/env python3
"""Compare each selected physical pad against a neutral checkpoint replay."""
import argparse
import os
from pathlib import Path

from play_ga2 import ROOT, default_exe
from probe_scene2 import State, guest


def control_words(frame, frames, locks, driven_pad=None):
    """Headless pad words for an isolated input-response comparison."""
    if locks not in (0, 2048, 4096, 6144):
        raise ValueError('invalid lock mask')
    masks = [locks | 1024, 0, 0, 0]
    if driven_pad is not None:
        if driven_pad not in range(1, 5):
            raise ValueError('pad must be between 1 and 4')
        masks[driven_pad - 1] |= ((128 if frame < frames // 2 else 16)
                                  | (1 if frame % 24 < 6 else 0))
    return tuple(masks)


def replay(args, driven_pad=None):
    game = guest(args, GA2_LOAD_STATE=str(args.checkpoint.resolve()))
    try:
        for frame in range(args.frames):
            game.step(control_words(frame, args.frames, args.locks, driven_pad))
            state = State(game.state_line)
            yield {pad: state.objs[2 * pad - 1][1:4] for pad in args.pads
                   if 2 * pad - 1 in state.objs}
    finally:
        game.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        'Use a live gameplay checkpoint. This checks input response, not character '
        'identity or scene completion; confirm those in RGB captures.'))
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('checkpoint', type=Path)
    native = ROOT / 'build/native' / ('ga2_boot.exe' if os.name == 'nt' else 'ga2_boot')
    parser.add_argument('--exe', type=Path, default=native if native.is_file() else default_exe())
    parser.add_argument('--pads', required=True, help='comma-separated physical pads, e.g. 2,4')
    parser.add_argument('--frames', type=int, default=220)
    parser.add_argument('--locks', type=int, choices=(0, 2048, 4096, 6144), default=6144,
                        help='practice lock bitmask: none 0, magic 2048, health 4096, both 6144 (default)')
    args = parser.parse_args()
    try:
        args.pads = tuple(map(int, args.pads.split(',')))
    except ValueError:
        parser.error('--pads requires comma-separated integers')
    if len(set(args.pads)) != len(args.pads) or any(pad not in range(1, 5) for pad in args.pads):
        parser.error('--pads requires distinct physical pads from 1 to 4')
    if args.frames < 2:
        parser.error('--frames must be at least 2')

    baseline = list(replay(args))
    passed = True
    for pad in args.pads:
        comparable = changed = 0
        for neutral, active in zip(baseline, replay(args, pad)):
            if pad in neutral and pad in active:
                comparable += 1
                changed += neutral[pad] != active[pad]
        print(f'Pad {pad}: {changed} changed / {comparable} comparable / {args.frames} total frames')
        passed &= changed > 0
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
