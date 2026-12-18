#!/usr/bin/env python3
"""Capture chosen frames from a checkpoint-loaded solo input segment.

Matches the end checkpoint before declaring success. This is not independent
boot replay and captures are not proof of continuous identity or control.
"""
import argparse
import os
from pathlib import Path

from audit_solo_unlocked import read_inputs
from play_ga2 import Guest, ROOT, default_exe
from stress_native_play import save_png


def parse_frames(value):
    try:
        frames = {int(item) for item in value.split(',')}
        if not frames or min(frames) < 1:
            raise ValueError
        return frames
    except ValueError as exc:
        raise argparse.ArgumentTypeError('expected comma-separated positive frame numbers') from exc


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs', type=Path, required=True)
    p.add_argument('--load', type=Path, required=True)
    p.add_argument('--expected', type=Path, required=True)
    p.add_argument('--frames', type=parse_frames, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    args = p.parse_args()
    words, start_bytes, expected = read_inputs(args.inputs), args.load.read_bytes(), args.expected.read_bytes()
    if any(len(s) < 21 or s[:17] != b'GA2-WORLD-STATE-2' for s in (start_bytes, expected)):
        p.error('both checkpoints must be native v2')
    start = int.from_bytes(start_bytes[17:21], 'little')
    if (start >= len(words) or int.from_bytes(expected[17:21], 'little') != len(words) or
            any(not start < f <= len(words) for f in args.frames)):
        p.error('invalid checkpoint or capture frame for input stream')
    args.output.mkdir(parents=True, exist_ok=False)
    output = args.output.resolve()
    env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
    env.update(GA2_STATE_STREAM='1', GA2_LOAD_STATE=str(args.load.resolve()),
               GA2_SAVE_STATE=str(output / 'end.state'), GA2_SAVE_AFTER=str(len(words)))
    guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
    try:
        for frame in range(start + 1, len(words) + 1):
            mask = words[frame - 1]
            mask = mask & ~1024 if frame in args.frames else mask | 1024
            picture = guest.step(mask)
            if picture:
                width, rgb = picture
                save_png(output / f'{frame:06}.png', f'P6\n{width} 224\n255\n'.encode() + rgb)
    finally:
        guest.close()
    if (output / 'end.state').read_bytes() != expected:
        raise RuntimeError('segment did not reproduce expected end checkpoint')
    print(f'Captured {len(args.frames)} frames and matched end checkpoint.')


if __name__ == '__main__':
    main()
