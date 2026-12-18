#!/usr/bin/env python3
"""Replay a checkpoint segment and save raw per-frame player actor telemetry.

Actor action IDs and shadow coordinates are native observations, not validated
fall, life, enemy, landing, or hardware oracles. The endpoint must match the
specified checkpoint; this does not replace independent boot replay.
"""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import tempfile

from autopilot import State
from play_ga2 import Guest, ROOT, default_exe


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint', type=Path, required=True)
    p.add_argument('--inputs', type=Path, required=True)
    p.add_argument('--expected', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    args = p.parse_args()
    initial, expected, inputs = args.checkpoint.read_bytes(), args.expected.read_bytes(), args.inputs.read_bytes()
    if len(initial) < 21 or initial[:17] != b'GA2-WORLD-STATE-2':
        p.error('invalid initial checkpoint')
    start = int.from_bytes(initial[17:21], 'little')
    try:
        rows = [tuple(map(int, line.split(b','))) for line in inputs.splitlines()]
        if not rows or any(len(row) != 4 or any(not 0 <= x <= (32767 if i == 0 else 1023 if i == 1 else 511)
                                                for i, x in enumerate(row)) for row in rows):
            raise ValueError
    except ValueError:
        p.error('invalid four-pad inputs')
    end = start + len(rows)
    if len(expected) < 21 or expected[:17] != b'GA2-WORLD-STATE-2' or int.from_bytes(expected[17:21], 'little') != end:
        p.error('expected checkpoint frame does not match segment length')
    args.output.mkdir(parents=True, exist_ok=False)
    fields = ('body_x', 'body_y', 'lane', 'action', 'shadow_x', 'shadow_y', 'shadow_depth')
    counts, missing = [0] * 4, [0] * 4
    first_action22 = [None] * 4
    with tempfile.TemporaryDirectory(prefix='ga2-actor-trace-') as temp:
        saved = Path(temp) / 'end.state'
        env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
        env.update(GA2_STATE_STREAM='1', GA2_STATE_ALL_OBJECTS='1', GA2_LOAD_STATE=str(args.checkpoint.resolve()),
                   GA2_SAVE_STATE=str(saved), GA2_SAVE_AFTER=str(end))
        guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
        try:
            with (args.output / 'actors.csv').open('w', newline='', encoding='ascii') as f:
                writer = csv.writer(f, lineterminator='\n')
                writer.writerow(['frame', 'scroll'] + [f'p{pad}_{field}' for pad in range(1, 5) for field in fields])
                for frame, words in enumerate(rows, start + 1):
                    guest.step((words[0] | 1024, *words[1:]))
                    state = State(guest.state_line)
                    row = [frame, state.scroll]
                    for pad in range(1, 5):
                        actor = (state.x, state.y, state.lane, state.state) if pad == 1 else (
                            state.objs.get(2 * (pad - 1), (None,) * 5)[1:])
                        shadow = state.objs.get(1 + 2 * (pad - 1), (None,) * 5)[1:4]
                        if actor[3] == 22:
                            counts[pad - 1] += 1
                            if first_action22[pad - 1] is None:
                                first_action22[pad - 1] = frame
                        if actor[3] is None or shadow[1] is None:
                            missing[pad - 1] += 1
                        row.extend((*actor, *shadow))
                    writer.writerow(row)
        finally:
            guest.close()
        if not saved.is_file() or saved.read_bytes() != expected:
            raise RuntimeError('segment replay did not match expected checkpoint')
    summary = {'initial_frame': start, 'end_frame': end, 'initial_sha256': sha(initial), 'expected_sha256': sha(expected),
               'input_sha256': sha(inputs), 'executable_sha256': sha(args.exe.read_bytes()), 'eeprom_sha256': sha(args.eeprom.read_bytes()),
               'trace_sha256': sha((args.output / 'actors.csv').read_bytes()), 'action_22_frames': counts,
               'first_action_22': first_action22, 'missing_actor_or_shadow_frames': missing,
               'qualification': 'Raw player action and shadow values, not validated life, fall, landing, or hardware oracles. P1 body fields use the state header; P2–P4 use object slots.'}
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(f'{start + 1}–{end}: checkpoint verified; action 22 frames {counts}, first {first_action22}')


if __name__ == '__main__':
    main()
