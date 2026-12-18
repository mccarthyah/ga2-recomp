#!/usr/bin/env python3
"""No-lock split-pad sweep with per-frame shadow outlier telemetry.

A shadow outlier is an exploratory position filter, not a validated fall/life
oracle. Cases keep all exact inputs and endpoint state/image hashes.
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


def pad_words(frame, common, third, period, stagger, action, draw=False):
    if frame < 0 or period < 1 or stagger < 0 or action not in (2, 3):
        raise ValueError('invalid pulse parameters')
    result = []
    for p in range(4):
        direction = third if p == 2 else common
        # Deliberately no automatic magic: isolate the jump/attack phases.
        result.append(direction | (action if (frame + stagger * p) % period < 4 else 0))
    if not draw:
        result[0] |= 1024
    return tuple(result)


def run_case(args, offset, spec):
    common, third, period, stagger, action = spec
    name = f'common{common}-p3{third}-p{period}-s{stagger}-a{action}'
    out = args.output / name
    out.mkdir()
    save = out / 'end.state'
    env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
    env.update(GA2_STATE_STREAM='1', GA2_STATE_ALL_OBJECTS='1',
               GA2_LOAD_STATE=str(args.checkpoint.resolve()),
               GA2_SAVE_STATE=str(save.resolve()), GA2_SAVE_AFTER=str(offset + args.frames))
    guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
    rows, image = [], None
    first_outlier = [None] * 4
    missing = [0] * 4
    max_y = [None] * 4
    try:
        for frame in range(args.frames):
            pads = pad_words(frame, common, third, period, stagger, action, frame == args.frames - 1)
            rows.append(','.join(map(str, pads)))
            image = guest.step(pads)
            state = State(guest.state_line)
            for p in range(4):
                shadow = state.objs.get(1 + 2 * p)
                if shadow is None:
                    missing[p] += 1
                    continue
                y = shadow[2]
                max_y[p] = y if max_y[p] is None else max(max_y[p], y)
                if y > args.shadow_limit and first_outlier[p] is None:
                    first_outlier[p] = offset + frame + 1
        scroll = state.scroll
    finally:
        guest.close()
    inputs = ('\n'.join(rows) + '\n').encode()
    (out / 'inputs.txt').write_bytes(inputs)
    width, pixels = image
    save_png(out / 'end.png', f'P6\n{width} 224\n255\n'.encode() + pixels)
    raw = save.read_bytes()
    if raw[:17] != b'GA2-WORLD-STATE-2' or int.from_bytes(raw[17:21], 'little') != offset + args.frames:
        raise RuntimeError(f'{name}: invalid endpoint')
    ram = raw[265:65801]
    return {'name': name, 'common': common, 'third': third, 'period': period, 'stagger': stagger,
            'action': action, 'hp': [ram[0x10c + 0x140 * p] for p in range(4)],
            'counter': [ram[0xb430 + 0x100 * p] for p in range(4)], 'scroll': scroll,
            'first_shadow_outlier': first_outlier, 'missing_shadow_frames': missing,
            'max_shadow_y': max_y, 'input_sha256': sha(inputs), 'state_sha256': sha(raw),
            'image_sha256': sha((out / 'end.png').read_bytes())}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--frames', type=int, default=300)
    p.add_argument('--jobs', type=int, choices=range(1, 5), default=4)
    p.add_argument('--shadow-limit', type=int, default=400)
    args = p.parse_args()
    if args.frames <= 0 or args.shadow_limit < 0:
        p.error('frames must be positive and shadow-limit nonnegative')
    raw = args.checkpoint.read_bytes()
    if len(raw) < 21 or raw[:17] != b'GA2-WORLD-STATE-2':
        p.error('checkpoint must be a native v2 state')
    offset = int.from_bytes(raw[17:21], 'little')
    args.output.mkdir(parents=True, exist_ok=False)
    dirs = (64, 80, 96, 128)
    specs = list(itertools.product(dirs, dirs, (24, 40), (0, 5), (2, 3)))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda spec: run_case(args, offset, spec), specs))
    summary = {'checkpoint_frame': offset, 'frames_per_case': args.frames, 'locks': 0,
               'shadow_limit': args.shadow_limit, 'checkpoint_sha256': sha(raw),
               'executable_sha256': sha(args.exe.read_bytes()), 'eeprom_sha256': sha(args.eeprom.read_bytes()),
               'results': results, 'qualification': 'Shadow position and endpoint bytes are provisional filters, not a validated fall or survival oracle.'}
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(f'{len(results)} no-lock split-pad cases completed from frame {offset}')


if __name__ == '__main__':
    main()
