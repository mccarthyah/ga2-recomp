#!/usr/bin/env python3
"""Capture a four-slot join attempt; rendering a frame does not prove a join."""
import argparse
from pathlib import Path
import subprocess

from stress_native_play import ROOT, save_png


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('--exe', type=Path, required=True)
    parser.add_argument('--output', type=Path, default=Path('build/four-player'))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    screenshot = args.output / 'join.png'
    screenshot.unlink(missing_ok=True)
    frames = []
    for i in range(801):
        coin = 512 if (20 <= i < 75 or 250 <= i < 780) and i % 20 < 7 else 0
        p1 = 6144 | coin | (256 if 100 <= i < 110 else 0) | (1024 if i < 800 else 0)
        others = []
        for slot in range(3):
            j = i - 160 * slot
            others.append(256 if 300 <= j < 310 else 1 if 350 <= j < 450 and i % 20 < 8 else 0)
        if 230 <= i < 780 and i % 20 < 7:
            others[0] |= 512
        frames.append(','.join(map(str, (p1, *others))))
    replay = args.output / 'inputs.txt'
    replay.write_text('\n'.join(frames) + '\n', encoding='ascii')
    result = subprocess.run([str(args.exe.resolve()), '--play-stream', '--eeprom', str(args.eeprom.resolve())],
                            cwd=ROOT, input=replay.read_bytes(), capture_output=True, timeout=120)
    if result.returncode or result.stdout[:800] != b'\n' * 800:
        parser.exit(1, result.stderr.decode(errors='replace') or 'Incomplete frame stream\n')
    save_png(screenshot, result.stdout[800:])
    print(f'{screenshot}: inspect for four active HUDs. This probe does not verify a join or a clear.')


if __name__ == '__main__':
    main()
