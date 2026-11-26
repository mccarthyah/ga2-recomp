#!/usr/bin/env python3
"""Replay character selection and verify the rendered hero responds to directional input."""
import argparse
from pathlib import Path
from statistics import median
import subprocess

from play_ga2 import FRAME_BYTES, PPM_HEADER, ROOT, default_exe


def run(eeprom, exe, direction, *, selecting=False):
    masks = []
    total = 120 if selecting else 1250 if direction in (16, 32, 80, 96) else 881
    for frame in range(total):
        if selecting:
            mask = direction if 15 <= frame < 85 else 256 if 100 <= frame < 110 else 0
        else:
            mask = 256 if 100 <= frame < 110 else direction if frame >= 850 else 0
        masks.append(str(mask | (1024 if frame != 880 else 0)))
    result = subprocess.run(
        [str(exe), '--play-stream', '--eeprom', str(eeprom)],
        cwd=ROOT, input=('\n'.join(masks) + '\n').encode(),
        stdout=subprocess.PIPE, check=True, timeout=60)
    if selecting:
        if result.stdout != b'\n' * total:
            raise ValueError('Unexpected output from the character-selection replay')
        return None
    expected = b'\n' * 880 + PPM_HEADER
    if not result.stdout.startswith(expected) or len(result.stdout) != len(expected) + FRAME_BYTES + total - 881:
        raise ValueError('Native stream did not return the expected Scene 1 frame')
    return result.stdout[len(expected):len(expected) + FRAME_BYTES]


def hero_position(frame):
    # At this replay checkpoint, Stern's blue kit is the only saturated blue
    # in this playfield region (exclude HUD and sky).
    points = []
    for y in range(75, 224):
        for x in range(30, 210):
            offset = 3 * (416 * y + x)
            r, g, b = frame[offset:offset + 3]
            if b >= 100 and b > r + 30 and b > g + 50:
                points.append((x, y))
    if len(points) < 100:
        raise ValueError('Expected Stern sprite in Scene 1')
    xs, ys = zip(*points)
    return median(xs), median(ys)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--dump', type=Path, help='write the moving Scene 1 frame as PPM')
    args = parser.parse_args()
    try:
        eeprom, exe = args.eeprom.resolve(), args.exe.resolve()
        idle_x, idle_y = hero_position(run(eeprom, exe, 0))
        moving = run(eeprom, exe, 64)
        moving_x, _ = hero_position(moving)
        for direction in (16, 32):
            run(eeprom, exe, direction, selecting=True)
        _, down_y = hero_position(run(eeprom, exe, 16))
        _, up_y = hero_position(run(eeprom, exe, 32))
        if moving_x < idle_x + 30:
            raise ValueError(f'Right did not move the hero far enough ({idle_x:g} → {moving_x:g})')
        if up_y > idle_y - 20 or down_y < idle_y + 20:
            raise ValueError(f'Expected vertical movement (up={up_y:g}, idle={idle_y:g}, down={down_y:g})')
        for diagonal in (80, 96):
            run(eeprom, exe, diagonal)
        if args.dump:
            args.dump.write_bytes(PPM_HEADER + moving)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f'Scene 1 movement check failed: {error}\n')
    print(f'Native Scene 1 movement verified: hero x={idle_x:g} idle, x={moving_x:g} holding Right; y={up_y:g} Up, {idle_y:g} idle, {down_y:g} Down')


if __name__ == '__main__':
    main()
