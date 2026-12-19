#!/usr/bin/env python3
"""Isolated-pad no-lock jump trials from the quartet's frame-20000 rock.

These trials do not certify landings or survival. Review endpoint images,
other pads and input responses; positions alone can represent falling actors.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import itertools
import json
import os
from pathlib import Path

from autopilot import State
from play_ga2 import Guest, ROOT
from stress_native_play import save_png


def parse_values(value, minimum, maximum, allowed=None):
    """Parse distinct bounded matrix values without silently changing a trial."""
    try:
        values = [int(item) for item in value.split(',')]
        if (not values or len(set(values)) != len(values) or
                any(not minimum <= n <= maximum or (allowed is not None and n not in allowed) for n in values)):
            raise ValueError
        return values
    except ValueError as exc:
        raise argparse.ArgumentTypeError('expected distinct, supported comma-separated integers') from exc


def build_sequence(vertical_frames, approach, direction, jump, vertical=32, face=64):
    """Build the fixed-length paired movement script; no credit or lock bits."""
    sequence = [vertical] * vertical_frames + [face] * 2 + [0] * 2 + [direction] * approach
    sequence += [direction | (2 if jump else 0)] * 7 + [direction] * 110
    if len(sequence) > 320:
        raise ValueError('movement script exceeds 320 frames')
    return sequence + [0] * (320 - len(sequence))


def trial(args, spec):
    vertical_frames, approach, direction, jump = spec
    name = f'{args.vertical}{vertical_frames:02d}-run{approach:02d}-dir{direction}-jump{jump}'
    dest = args.output / name
    dest.mkdir()
    # Other physical pads stay neutral; the first pad also carries render control.
    sequence = build_sequence(vertical_frames, approach, direction, jump,
                              vertical=32 if args.vertical == 'up' else 16, face=args.face_direction)
    words = []
    for i, mask in enumerate(sequence):
        pads = [0, 0, 0, 0]
        pads[args.pad - 1] = mask
        if i != len(sequence) - 1:
            pads[0] |= 1024
        words.append(tuple(pads))
    log = dest / 'inputs.txt'
    log.write_text(''.join(','.join(map(str, row)) + '\n' for row in words), encoding='ascii')
    end = dest / 'end.state'
    env = dict(os.environ, GA2_STATE_STREAM='1', GA2_STATE_ALL_OBJECTS='1',
               GA2_LOAD_STATE=str(args.checkpoint.resolve()), GA2_SAVE_STATE=str(end.resolve()),
               GA2_SAVE_AFTER=str(args.frame_start + len(words)))
    guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
    samples, failure = [], None
    try:
        for i, pads in enumerate(words):
            try:
                rgb = guest.step(pads)
            except RuntimeError as exc:
                failure = str(exc)
                break
            state = State(guest.state_line)
            if i % 20 == 19 or i == len(words) - 1:
                samples.append({'frame': args.frame_start + i + 1, 'scroll': state.scroll,
                                'shadows': [state.objs.get(2 * p + 1) for p in range(4)],
                                'driven_actor': state.objs.get(2 * (args.pad - 1)) if args.pad != 1 else None,
                                'p1_state': [state.x, state.y, state.lane, state.state]})
            if rgb:
                width, pixels = rgb
                save_png(dest / 'end.png', f'P6\n{width} 224\n255\n'.encode() + pixels)
    finally:
        guest.close()
    return {'id': name, 'up': vertical_frames if args.vertical == 'up' else None,
            'vertical': args.vertical, 'vertical_frames': vertical_frames,
            'approach': approach, 'direction': direction, 'jump': bool(jump),
            'error': failure, 'samples': samples, 'inputs_sha256': hashlib.sha256(log.read_bytes()).hexdigest(),
            'end_state_sha256': hashlib.sha256(end.read_bytes()).hexdigest() if end.exists() else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkpoint', type=Path, default=ROOT / 'playtest-checkpoints/quartet/no-lock-progress/forest-ledge-20000.state')
    parser.add_argument('--frame-start', type=int, default=20000)
    parser.add_argument('--exe', type=Path, default=ROOT / 'build/ga2_boot')
    parser.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    parser.add_argument('--pad', type=int, choices=range(1, 5), default=2)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--jobs', type=int, choices=range(1, 5), default=4)
    parser.add_argument('--approaches', default='0,10,20,30', help='comma-separated run-up lengths (0–100)')
    parser.add_argument('--vertical-frames', default='0,16,32,48', help='comma-separated vertical durations (0–100)')
    parser.add_argument('--vertical', choices=('up', 'down'), default='up')
    parser.add_argument('--face-direction', type=int, choices=(64, 128), default=64,
                        help='first horizontal tap: 64 right or 128 left')
    parser.add_argument('--directions', default='64,80,96',
                        help='comma-separated travel masks: 64/80/96 right or 128/144/160 left')
    args = parser.parse_args()
    try:
        approaches = parse_values(args.approaches, 0, 100)
        vertical_frames = parse_values(args.vertical_frames, 0, 100)
        directions = parse_values(args.directions, 64, 160, {64, 80, 96, 128, 144, 160})
    except argparse.ArgumentTypeError as exc:
        parser.error(str(exc))
    if max(approaches) + max(vertical_frames) > 199:
        parser.error('vertical duration plus approach must not exceed 199 frames')
    header = args.checkpoint.read_bytes()[:21]
    if header[:17] != b'GA2-WORLD-STATE-2' or len(header) != 21 or int.from_bytes(header[17:21], 'little') != args.frame_start:
        parser.error('frame-start must match a native v2 checkpoint')
    args.output.mkdir(parents=True, exist_ok=False)
    # Paired jump/no-jump controls share the same duration and movement.
    cases = list(itertools.product(vertical_frames, approaches, directions, (0, 1)))
    with ThreadPoolExecutor(max_workers=args.jobs) as executor:
        results = list(executor.map(lambda spec: trial(args, spec), cases))
    data = {'checkpoint_sha256': hashlib.sha256(args.checkpoint.read_bytes()).hexdigest(),
            'checkpoint_frame': args.frame_start, 'pad': args.pad, 'locks': 0,
            'vertical': args.vertical, 'vertical_frames': vertical_frames, 'approaches': approaches,
            'directions': directions, 'face_direction': args.face_direction,
            'eeprom_sha256': hashlib.sha256(args.eeprom.read_bytes()).hexdigest(),
            'executable_sha256': hashlib.sha256(args.exe.read_bytes()).hexdigest(),
            'qualification': 'Positions and screenshots are observations, not a landing or survival oracle.',
            'results': results}
    (args.output / 'matrix.json').write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    print(f"{len(results)} cases; {sum(bool(r['error']) for r in results)} native stops", flush=True)


if __name__ == '__main__':
    main()
