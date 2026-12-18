#!/usr/bin/env python3
"""Run a fixed, finite no-lock quartet forest policy matrix.

The matrix records observations, not automatic success or survival judgments.
Inspect sampled RGB and independently replay any interesting point from boot.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess

from play_ga2 import ROOT, default_exe
from quartet_damage_trace import sha256


def cases():
    result = []
    for direction in (16, 32, 64, 80, 96, 128):
        for action in (1, 2, 3):
            result.append((f'd{direction}-a{action}', ['--policy', 'forward', '--direction', str(direction),
                                                      '--action', str(action)]))
    for reach in (12, 24, 48, 72):
        for action in (1, 3):
            result.append((f'aim-r{reach}-a{action}', ['--policy', 'aim-live', '--native-lane', '--no-magic',
                                                       '--aim-attack', str(action), '--reach', str(reach)]))
    return result


def run_case(args, root, offset, spec):
    name, options = spec
    dest = root / name
    command = ['python3', str(ROOT / 'tools/probe_coop_progress.py'), str(args.eeprom.resolve()), '4',
               '--exe', str(args.exe.resolve()), '--load', str(args.checkpoint.resolve()), '--locks', '0',
               '--frames', '3200', '--stride', '800', '--output', str(dest), *options]
    env = {key: value for key, value in os.environ.items() if not key.startswith('GA2_')}
    with (root / (name + '.log')).open('w', encoding='utf-8') as log:
        result = subprocess.run(command, stdout=log, stderr=log, cwd=ROOT, env=env)
    if result.returncode:
        raise RuntimeError(f'{name} exited {result.returncode}; inspect {name}.log')
    state, inputs = (dest / 'end.state').read_bytes(), (dest / 'inputs.txt').read_bytes()
    image = (dest / f'{offset + 3200:06d}.png').read_bytes()
    if (state[:17] != b'GA2-WORLD-STATE-2' or int.from_bytes(state[17:21], 'little') != offset + 3200 or
            len(inputs.splitlines()) != 3200):
        raise RuntimeError(f'{name} has an invalid endpoint or input timeline')
    return {'name': name, 'arguments': options, 'state_sha256': sha256(state),
            'input_sha256': sha256(inputs), 'image_sha256': sha256(image)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path, help='new output directory')
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--jobs', type=int, choices=range(1, 5), default=4)
    args = p.parse_args()
    checkpoint = args.checkpoint.read_bytes()
    if len(checkpoint) < 21 or checkpoint[:17] != b'GA2-WORLD-STATE-2':
        p.error('checkpoint must be native v2')
    offset = int.from_bytes(checkpoint[17:21], 'little')
    args.output.mkdir(parents=True, exist_ok=False)
    root = args.output.resolve()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda spec: run_case(args, root, offset, spec), cases()))
    summary = {'checkpoint_frame': offset, 'frames_per_case': 3200, 'locks': 0,
               'checkpoint_sha256': sha256(checkpoint), 'executable_sha256': sha256(args.exe.read_bytes()),
               'eeprom_sha256': sha256(args.eeprom.read_bytes()), 'results': results,
               'qualification': 'Endpoint images are sampled observations; neither HUDs nor state slots establish survival or a clear.'}
    (root / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(f'{len(results)} no-lock cases completed from frame {offset}')


if __name__ == '__main__':
    main()
