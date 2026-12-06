#!/usr/bin/env python3
"""Finite no-lock ledge jump timing grid with separate per-pad onset times.

The slot-Y screen and candidate RAM bytes are exploratory signals, not a
validated fall, landing, life, or hardware oracle. Each case preserves exact
inputs and endpoint hashes. One pulse per player; no automatic magic.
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


def pad_words(frame, direction, mid, lag, lead, width, action, draw=False):
    if frame < 0 or min(mid, lag, lead) < 0 or width <= 0 or action not in (2, 3):
        raise ValueError('invalid jump timing')
    starts = (mid, mid, lag, lead)
    result = [direction | (action if start <= frame < start + width else 0) for start in starts]
    if not draw:
        result[0] |= 1024
    return tuple(result)


def p4_words(frame, direction, delay, others, width, draw=False):
    """Steer pad 4 with one jump pulse; keep the other pads on one mask."""
    if frame < 0 or delay < 0 or width <= 0 or not 0 <= others < 256:
        raise ValueError('invalid P4 jump timing')
    words = [others, others, others, direction | (2 if delay <= frame < delay + width else 0)]
    if not draw:
        words[0] |= 1024
    return tuple(words)


def p4_lane_words(frame, direction, lane, lane_frames, delay, width, draw=False):
    """Move pad 4 in a lane first, then approach and issue one jump pulse."""
    if frame < 0 or lane not in (0, 16, 32) or min(lane_frames, delay) < 0 or width <= 0:
        raise ValueError('invalid lane/jump timing')
    mask = lane if frame < lane_frames else direction | (
        2 if lane_frames + delay <= frame < lane_frames + delay + width else 0)
    return (0 if draw else 1024, 0, 0, mask)


def run_case(args, offset, spec):
    if args.mode == 'quartet':
        direction, mid, lag, lead, width, action = spec
        name = f'd{direction}-m{mid}-p3{lag}-p4{lead}-w{width}-a{action}'
        details = {'direction': direction, 'mid': mid, 'lag': lag, 'lead': lead,
                   'width': width, 'action': action}
    elif args.mode == 'p4-only':
        direction, delay, others, width = spec
        name = f'p4d{direction}-delay{delay}-others{others}-w{width}'
        details = {'direction': direction, 'delay': delay, 'others': others, 'width': width}
    else:
        direction, lane, lane_frames, delay, width = spec
        name = f'p4d{direction}-lane{lane}-t{lane_frames}-delay{delay}-w{width}'
        details = {'direction': direction, 'lane': lane, 'lane_frames': lane_frames,
                   'delay': delay, 'width': width}
    out = args.output / name
    out.mkdir()
    save = out / 'end.state'
    env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
    env.update(GA2_STATE_STREAM='1', GA2_STATE_ALL_OBJECTS='1',
               GA2_LOAD_STATE=str(args.checkpoint.resolve()),
               GA2_SAVE_STATE=str(save.resolve()), GA2_SAVE_AFTER=str(offset + args.frames))
    guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
    rows, image, first_outlier, missing, max_y = [], None, [None] * 4, [0] * 4, [None] * 4
    try:
        for frame in range(args.frames):
            if args.mode == 'quartet':
                pads = pad_words(frame, direction, mid, lag, lead, width, action, frame == args.frames - 1)
            elif args.mode == 'p4-only':
                pads = p4_words(frame, direction, delay, others, width, frame == args.frames - 1)
            else:
                pads = p4_lane_words(frame, direction, lane, lane_frames, delay, width, frame == args.frames - 1)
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
        final_shadows = [list(state.objs[1 + 2 * p]) if 1 + 2 * p in state.objs else None for p in range(4)]
    finally:
        guest.close()
    inputs = ('\n'.join(rows) + '\n').encode()
    (out / 'inputs.txt').write_bytes(inputs)
    width_px, pixels = image
    save_png(out / 'end.png', f'P6\n{width_px} 224\n255\n'.encode() + pixels)
    raw = save.read_bytes()
    if raw[:17] != b'GA2-WORLD-STATE-2' or int.from_bytes(raw[17:21], 'little') != offset + args.frames:
        raise RuntimeError(f'{name}: invalid endpoint')
    ram = raw[265:65801]
    return {'name': name, **details, 'hp': [ram[0x10c + 0x140 * p] for p in range(4)],
            'counter': [ram[0xb430 + 0x100 * p] for p in range(4)], 'scroll': scroll,
            'first_shadow_outlier': first_outlier, 'missing_shadow_frames': missing,
            'max_shadow_y': max_y, 'final_shadows': final_shadows, 'input_sha256': sha(inputs),
            'state_sha256': sha(raw), 'image_sha256': sha((out / 'end.png').read_bytes())}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--mode', choices=('quartet', 'p4-only', 'p4-lane'), default='quartet')
    p.add_argument('--frames', type=int, default=180)
    p.add_argument('--jobs', type=int, choices=range(1, 5), default=4)
    p.add_argument('--shadow-limit', type=int, default=400)
    args = p.parse_args()
    minimum = {'quartet': 98, 'p4-only': 64, 'p4-lane': 69}[args.mode]
    if args.frames < minimum or not 0 <= args.shadow_limit < 65535:
        p.error(f'frames must be at least {minimum} and shadow-limit must fit in uint16')
    raw = args.checkpoint.read_bytes()
    if len(raw) < 21 or raw[:17] != b'GA2-WORLD-STATE-2':
        p.error('checkpoint must be a native v2 state')
    offset = int.from_bytes(raw[17:21], 'little')
    args.output.mkdir(parents=True, exist_ok=False)
    if args.mode == 'quartet':
        specs = list(itertools.product((64, 96), (10, 25, 40), (30, 60, 90), (0, 10, 20), (4, 8), (2,)))
    elif args.mode == 'p4-only':
        specs = list(itertools.product((64, 80, 96), range(0, 61, 5), (0, 128), (4,)))
    else:
        specs = list(itertools.product((64, 96), (0, 16, 32), (0, 15, 30, 45), (0, 5, 10, 15, 20), (4,)))
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda spec: run_case(args, offset, spec), specs))
    summary = {'checkpoint_frame': offset, 'frames_per_case': args.frames, 'mode': args.mode, 'locks': 0,
               'shadow_limit': args.shadow_limit, 'checkpoint_sha256': sha(raw),
               'executable_sha256': sha(args.exe.read_bytes()), 'eeprom_sha256': sha(args.eeprom.read_bytes()),
               'results': results, 'qualification': 'Shadow Y and candidate bytes are provisional signals, not validated fall, landing, survival, or hardware oracles.'}
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(f'{len(results)} no-lock timed-jump cases completed from frame {offset}')


if __name__ == '__main__':
    main()
