#!/usr/bin/env python3
"""Replay character selection and verify the rendered hero responds to directional input."""
import argparse
from pathlib import Path
from statistics import median
import subprocess

from play_ga2 import PPM_HEADERS, PPM_HEADER_SIZE, ROOT, default_exe


def run(eeprom, exe, direction, *, selecting=False, action=False):
    masks = []
    total = 120 if selecting else 1350 if action else 2600 if direction == 64 else 1250 if direction in (16, 32, 80, 96) else 881
    for frame in range(total):
        if selecting:
            mask = direction if 15 <= frame < 85 else 256 if 100 <= frame < 110 else 0
        else:
            mask = 256 if 100 <= frame < 110 else direction if frame >= 850 else 0
        if action and frame >= 850 and frame % 18 >= 9:
            mask &= ~7
        masks.append(str(mask | (1024 if frame != 880 else 0)))
    result = subprocess.run(
        [str(exe), '--play-stream', '--eeprom', str(eeprom)],
        cwd=ROOT, input=('\n'.join(masks) + '\n').encode(),
        stdout=subprocess.PIPE, check=True, timeout=60)
    if selecting:
        if result.stdout != b'\n' * total:
            raise ValueError('Unexpected output from the character-selection replay')
        return None
    header = result.stdout[880:880 + PPM_HEADER_SIZE]
    width = PPM_HEADERS.get(header)
    if width is None or not result.stdout.startswith(b'\n' * 880):
        raise ValueError('Native stream did not return the expected Scene 1 frame')
    size = width * 224 * 3
    start = 880 + PPM_HEADER_SIZE
    if len(result.stdout) != start + size + total - 881:
        raise ValueError('Scene 1 replay returned an incomplete frame')
    return width, result.stdout[start:start + size]


def check_all_character_actions(eeprom, exe):
    # Up selects the previous portrait; Down pulses select the next two.
    for direction, pulses in ((32, 0), (32, 1), (16, 1), (16, 2)):
        masks = []
        for frame in range(6500):
            selecting = any(155 + 42 * i <= frame < 162 + 42 * i for i in range(pulses))
            move = 64 if frame % 240 < 150 else 80
            action = (1, 2, 4)[(frame - 850) // 240 % 3] if frame % 18 < 8 else 0
            mask = direction if selecting else 256 if 260 <= frame < 270 else (move | action) if frame >= 850 else 0
            masks.append(str(mask | (0 if frame == 900 else 1024)))
        result = subprocess.run(
            [str(exe), '--play-stream', '--eeprom', str(eeprom)], cwd=ROOT,
            input=('\n'.join(masks) + '\n').encode(), stdout=subprocess.PIPE, check=True, timeout=60)
        begin = 900 + PPM_HEADER_SIZE
        end = begin + 320 * 224 * 3
        if (result.stdout[:900] != b'\n' * 900
                or PPM_HEADERS.get(result.stdout[900:begin]) != 320
                or result.stdout[end:] != b'\n' * 5599
                or len(set(result.stdout[begin:end])) < 16):
            raise ValueError(f'Character action replay did not render Scene 1 ({direction=}, {pulses=})')


def check_moving_magic(eeprom, exe, direction, cast):
    # Cast after approaching scene objects; casting in place misses the hit callback.
    masks = []
    for frame in range(cast + 500):
        move = direction if 850 <= frame < cast + 120 else 0
        spell = 4 if cast <= frame < cast + 10 else 0
        mask = 256 if 100 <= frame < 110 else move | spell
        masks.append(str(mask | 1024))
    result = subprocess.run(
        [str(exe), '--play-stream', '--eeprom', str(eeprom)],
        cwd=ROOT, input=('\n'.join(masks) + '\n').encode(),
        stdout=subprocess.PIPE, check=True, timeout=60)
    if result.stdout != b'\n' * len(masks):
        raise ValueError('Moving magic replay did not complete')


def hero_position(frame):
    width, pixels = frame
    # At this replay checkpoint, Stern's blue kit is the only saturated blue
    # in this playfield region (exclude HUD and sky).
    points = []
    for y in range(75, 224):
        for x in range(30, 210):
            offset = 3 * (width * y + x)
            r, g, b = pixels[offset:offset + 3]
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
        for action in (1, 2, 4, 65):
            width, _ = run(eeprom, exe, action, action=True)
            if width != 320:
                raise ValueError(f'Expected Scene 1 320-pixel video mode, got {width}')
        for direction, cast in ((64, 950), (96, 950), (80, 950), (96, 1200)):
            check_moving_magic(eeprom, exe, direction, cast)
        check_all_character_actions(eeprom, exe)
        if args.dump:
            width, pixels = moving
            args.dump.write_bytes(f'P6\n{width} 224\n255\n'.encode() + pixels)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f'Scene 1 movement check failed: {error}\n')
    print(f'Native Scene 1 movement verified: hero x={idle_x:g} idle, x={moving_x:g} holding Right; y={up_y:g} Up, {idle_y:g} idle, {down_y:g} Down')


if __name__ == '__main__':
    main()
