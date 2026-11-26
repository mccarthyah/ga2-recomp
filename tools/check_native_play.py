#!/usr/bin/env python3
"""Replay character selection and verify the rendered hero responds to Right."""
import argparse
from pathlib import Path
from statistics import median
import subprocess

from play_ga2 import FRAME_BYTES, PPM_HEADER, ROOT, default_exe


def run(eeprom, exe, move):
    masks = []
    for frame in range(881):
        mask = 256 if 100 <= frame < 110 else 64 if move and frame >= 850 else 0
        masks.append(str(mask | (1024 if frame != 880 else 0)))
    result = subprocess.run(
        [str(exe), '--play-stream', '--eeprom', str(eeprom)],
        cwd=ROOT, input=('\n'.join(masks) + '\n').encode(),
        stdout=subprocess.PIPE, check=True, timeout=60)
    expected = b'\n' * 880 + PPM_HEADER
    if not result.stdout.startswith(expected) or len(result.stdout) != len(expected) + FRAME_BYTES:
        raise ValueError('Native stream did not return the expected Scene 1 frame')
    return result.stdout[len(expected):]


def hero_x(frame):
    # At this replay checkpoint, Stern's blue kit is the only saturated blue
    # in this playfield region (exclude HUD and sky).
    xs = []
    for y in range(120, 192):
        for x in range(30, 210):
            offset = 3 * (416 * y + x)
            r, g, b = frame[offset:offset + 3]
            if b >= 100 and b > r + 30 and b > g + 50:
                xs.append(x)
    if len(xs) < 100:
        raise ValueError('Expected Stern sprite in Scene 1')
    return median(xs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--dump', type=Path, help='write the moving Scene 1 frame as PPM')
    args = parser.parse_args()
    try:
        idle = run(args.eeprom.resolve(), args.exe.resolve(), False)
        moving = run(args.eeprom.resolve(), args.exe.resolve(), True)
        idle_x, moving_x = hero_x(idle), hero_x(moving)
        if moving_x < idle_x + 30:
            raise ValueError(f'Right did not move the hero far enough ({idle_x:g} → {moving_x:g})')
        if args.dump:
            args.dump.write_bytes(PPM_HEADER + moving)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f'Scene 1 movement check failed: {error}\n')
    print(f'Native Scene 1 movement verified: hero x={idle_x:g} idle, x={moving_x:g} holding Right')


if __name__ == '__main__':
    main()
