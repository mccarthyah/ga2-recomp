#!/usr/bin/env python3
"""Capture a four-slot join attempt; rendering a frame does not prove a join."""
import argparse
import hashlib
from pathlib import Path
import subprocess

from stress_native_play import ROOT, save_png
from play_ga2 import PPM_HEADER_SIZE

JOIN_RGB_SHA256 = "75a1832ea5f264017fa68280b2461b915aaf3e28a3e5929b42713c422ed12dbd"


def four_player_route(frames):
    for i in range(frames):
        # Enter Test, select Game Assignments, cycle Cabinet Type 2P -> 3P -> 4P,
        # then exit both menus. The seed file itself is never modified.
        test = any(t <= i < t + 10 for t in (10, 360, 750, 880, 1060, 1320))
        service = ((100 <= i < 330 or 480 <= i < 720) and i % 40 < 8
                   or any(t <= i < t + 8 for t in (960, 1000, 1140, 1180, 1220, 1260)))
        j = i - 1400
        coin = 512 if 0 <= j < 950 and j % 20 < 7 else 0
        p1 = 6144 | coin | (256 if 100 <= j < 110 else 0)
        p1 |= 8192 if test else 16384 if service else 0
        others = []
        for slot in range(3):
            join = j - 160 * slot
            others.append(256 if 300 <= join < 310 else 1 if 350 <= join < 450 and j % 20 < 8 else 0)
        if i >= 2400:
            p1 = 6144 | 64 | (1 if i % 20 < 8 else 0)
            others = [64 | (1 if (i + slot * 4) % 20 < 8 else 0) for slot in range(3)]
        yield (p1, *others)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=Path('build/four-player'))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    screenshot = args.output / 'join.png'
    screenshot.unlink(missing_ok=True)
    capture = 3200
    frames = [','.join(map(str, (p1 | (1024 if i < capture else 0), *others)))
              for i, (p1, *others) in enumerate(four_player_route(capture + 1))]
    replay = args.output / 'inputs.txt'
    replay.write_text('\n'.join(frames) + '\n', encoding='ascii')
    result = subprocess.run([str(args.exe.resolve()), '--play-stream', '--eeprom', str(args.eeprom.resolve())],
                            cwd=ROOT, input=replay.read_bytes(), capture_output=True, timeout=120)
    if result.returncode or result.stdout[:capture] != b'\n' * capture:
        parser.exit(1, result.stderr.decode(errors='replace') or 'Incomplete frame stream\n')
    frame = result.stdout[capture:]
    save_png(screenshot, frame)
    if hashlib.sha256(frame[PPM_HEADER_SIZE:]).hexdigest() != JOIN_RGB_SHA256:
        parser.exit(1, f'{screenshot}: four-player gameplay checkpoint did not match\n')
    print(f'{screenshot}: four-player gameplay checkpoint matched; Stage 1 clear not tested.')


if __name__ == '__main__':
    main()
