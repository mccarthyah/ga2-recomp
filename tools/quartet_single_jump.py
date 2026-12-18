#!/usr/bin/env python3
"""Explore one pad's timed jump with the other three pads neutral.

Transient shadow-coordinate outliers can occur during a jump over a gap.
Endpoint ground-state/position screens and raw candidate bytes are exploratory,
not validated landing, life, survival, or hardware oracles.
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


def pad_words(frame, pad, direction, delay, width, draw=False):
    if frame < 0 or pad not in (1, 2, 3, 4) or delay < 0 or width <= 0:
        raise ValueError('invalid single-pad jump')
    words = [0, 0, 0, 0]
    words[pad - 1] = direction | (2 if delay <= frame < delay + width else 0)
    if not draw:
        words[0] |= 1024
    return tuple(words)


def body(state, pad):
    if pad == 1:
        return (state.x, state.y, state.lane, state.state)
    actor = state.objs.get(2 * (pad - 1))
    return actor[1:] if actor else None


def run_case(args, offset, spec):
    direction, delay = spec
    name = f'p{args.pad}-d{direction}-delay{delay}-w4'
    out = args.output / name
    out.mkdir()
    save = out / 'end.state'
    env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
    env.update(GA2_STATE_STREAM='1', GA2_STATE_ALL_OBJECTS='1',
               GA2_LOAD_STATE=str(args.checkpoint.resolve()),
               GA2_SAVE_STATE=str(save.resolve()), GA2_SAVE_AFTER=str(offset + args.frames))
    guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
    rows, image = [], None
    max_y, missing, settled = [None] * 4, [0] * 4, [0] * 4
    try:
        for frame in range(args.frames):
            pads = pad_words(frame, args.pad, direction, delay, 4, frame == args.frames - 1)
            rows.append(','.join(map(str, pads)))
            image = guest.step(pads)
            state = State(guest.state_line)
            for p in range(4):
                shadow, actor = state.objs.get(1 + 2 * p), body(state, p + 1)
                if shadow is None or actor is None:
                    missing[p] += 1
                    settled[p] = 0
                    continue
                y = shadow[2]
                max_y[p] = y if max_y[p] is None else max(max_y[p], y)
                # This is a heuristic observed ground-ish state, not a landing oracle.
                settled[p] = settled[p] + 1 if actor[3] in (0, 1) and y <= args.shadow_limit else 0
        final_body = [list(body(state, p + 1)) if body(state, p + 1) else None for p in range(4)]
        final_shadow = [list(state.objs[1 + 2 * p]) if 1 + 2 * p in state.objs else None for p in range(4)]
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
    return {'name': name, 'pad': args.pad, 'direction': direction, 'delay': delay, 'width': 4,
            'hp': [ram[0x10c + 0x140 * p] for p in range(4)],
            'counter': [ram[0xb430 + 0x100 * p] for p in range(4)], 'scroll': scroll,
            'max_shadow_y': max_y, 'missing_frames': missing, 'final_ground_like_frames': settled,
            'final_body': final_body, 'final_shadow': final_shadow, 'input_sha256': sha(inputs),
            'state_sha256': sha(raw), 'image_sha256': sha((out / 'end.png').read_bytes())}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--pad', type=int, choices=(1, 2, 3, 4), required=True)
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--frames', type=int, default=180)
    p.add_argument('--jobs', type=int, choices=range(1, 5), default=4)
    p.add_argument('--shadow-limit', type=int, default=400)
    args = p.parse_args()
    if args.frames < 94 or not 0 <= args.shadow_limit < 65535:
        p.error('frames must be at least 94 and shadow-limit must fit in uint16')
    raw = args.checkpoint.read_bytes()
    if len(raw) < 21 or raw[:17] != b'GA2-WORLD-STATE-2':
        p.error('checkpoint must be a native v2 state')
    offset = int.from_bytes(raw[17:21], 'little')
    args.output.mkdir(parents=True, exist_ok=False)
    specs = list(itertools.product((64, 96), range(0, 91, 5)))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda spec: run_case(args, offset, spec), specs))
    summary = {'checkpoint_frame': offset, 'frames_per_case': args.frames, 'pad': args.pad, 'locks': 0,
               'shadow_limit': args.shadow_limit, 'checkpoint_sha256': sha(raw),
               'executable_sha256': sha(args.exe.read_bytes()), 'eeprom_sha256': sha(args.eeprom.read_bytes()),
               'results': results, 'qualification': 'Body state, shadow Y and candidate bytes are provisional screens, not validated landing or survival oracles.'}
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(f'{len(results)} no-lock single-pad jump cases completed from frame {offset}')


if __name__ == '__main__':
    main()
