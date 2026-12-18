#!/usr/bin/env python3
"""Run a finite, unlocked four-pad pulse matrix from a native checkpoint.

Outputs are exploratory endpoint observations, not life-state or clear proofs.
Inspect images and independently audit promising input timelines from boot.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import itertools
import json
import os
from pathlib import Path

from autopilot import State
from play_ga2 import Guest, ROOT, default_exe
from stress_native_play import save_png


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pulse_pads(frame, direction, period, width, stagger, magic, draw=False):
    """Produce one frame of pad inputs; render bit is P1-only and not a lock."""
    if period <= 0 or not 0 < width <= period or frame < 0 or stagger < 0:
        raise ValueError('invalid pulse parameters')
    words = []
    for pad in range(4):
        action = 4 if magic and (frame + 61 * pad) % 330 < 6 else (
            3 if (frame + stagger * pad) % period < width else 0)
        words.append(direction | action)
    if not draw:
        words[0] |= 1024
    return tuple(words)


def run_case(args, root, offset, spec):
    direction, period, width, stagger = spec
    name = f'd{direction}-p{period}-w{width}-s{stagger}'
    out = root / name
    out.mkdir()
    state_path = out / 'end.state'
    env = {key: val for key, val in os.environ.items() if not key.startswith('GA2_')}
    env.update(GA2_STATE_STREAM='1', GA2_LOAD_STATE=str(args.checkpoint.resolve()),
               GA2_SAVE_STATE=str(state_path), GA2_SAVE_AFTER=str(offset + args.frames))
    guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
    rows, image = [], None
    try:
        for frame in range(args.frames):
            pads = pulse_pads(frame, direction, period, width, stagger, args.magic,
                              draw=frame == args.frames - 1)
            rows.append(','.join(map(str, pads)))
            image = guest.step(pads)
        final = State(guest.state_line)
    finally:
        guest.close()
    input_data = ('\n'.join(rows) + '\n').encode()
    (out / 'inputs.txt').write_bytes(input_data)
    width_px, pixels = image
    save_png(out / 'end.png', f'P6\n{width_px} 224\n255\n'.encode() + pixels)
    state = state_path.read_bytes()
    if state[:17] != b'GA2-WORLD-STATE-2' or int.from_bytes(state[17:21], 'little') != offset + args.frames:
        raise RuntimeError(f'{name}: invalid native endpoint')
    ram = state[265:65801]
    if len(ram) != 65536:
        raise RuntimeError(f'{name}: truncated work RAM')
    return {'name': name, 'direction': direction, 'period': period, 'width': width, 'stagger': stagger,
            'hp': [ram[0x10c + 0x140 * i] for i in range(4)],
            'counter': [ram[0xb430 + 0x100 * i] for i in range(4)],
            'scroll': final.scroll, 'state_sha256': sha(state), 'input_sha256': sha(input_data),
            'image_sha256': sha((out / 'end.png').read_bytes())}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path, help='new directory')
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--frames', type=int, default=2000)
    p.add_argument('--jobs', type=int, choices=range(1, 5), default=4)
    p.add_argument('--directions', nargs='+', type=int, choices=(16, 32, 64, 80, 96, 128), default=(16, 32, 64, 80))
    p.add_argument('--magic', action='store_true')
    args = p.parse_args()
    if args.frames <= 0 or len(set(args.directions)) != len(args.directions):
        p.error('frames must be positive and directions unique')
    checkpoint = args.checkpoint.read_bytes()
    if len(checkpoint) < 21 or checkpoint[:17] != b'GA2-WORLD-STATE-2':
        p.error('checkpoint must be a native v2 state')
    offset = int.from_bytes(checkpoint[17:21], 'little')
    args.output.mkdir(parents=True, exist_ok=False)
    root = args.output.resolve()
    specs = list(itertools.product(args.directions, (24, 40, 60), (4, 8), (0, 5)))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda case: run_case(args, root, offset, case), specs))
    summary = {'checkpoint_frame': offset, 'frames_per_case': args.frames, 'locks': 0,
               'magic': args.magic, 'checkpoint_sha256': sha(checkpoint),
               'executable_sha256': sha(args.exe.read_bytes()), 'eeprom_sha256': sha(args.eeprom.read_bytes()),
               'results': results, 'qualification': 'Endpoint signals do not prove survival or a clear.'}
    (root / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(f'{len(results)} no-lock cases completed from frame {offset}')


if __name__ == '__main__':
    main()
