#!/usr/bin/env python3
"""Boot-replay and record player-associated shadow Y values every frame.

Values are native slot telemetry, not validated fall, landing, life, or
hardware-reference oracles. Outliers can also reflect camera/terrain effects.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile

from autopilot import State
from play_ga2 import Guest, ROOT, default_exe

MISSING = 65535


def sha(data):
    return hashlib.sha256(data).hexdigest()


def intervals(values, start, predicate):
    runs, first = [], None
    for frame, value in enumerate(values, 1):
        active = frame >= start and predicate(value)
        if active and first is None:
            first = frame
        elif not active and first is not None:
            runs.append([first, frame - 1])
            first = None
    if first is not None:
        runs.append([first, len(values)])
    return runs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs', type=Path, required=True)
    p.add_argument('--expected', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--audit-from', type=int, default=3201)
    p.add_argument('--shadow-limit', type=int, default=400)
    args = p.parse_args()
    rows = []
    for frame, line in enumerate(args.inputs.read_text(encoding='ascii').splitlines(), 1):
        try:
            pads = tuple(map(int, line.split(',')))
        except ValueError:
            p.error(f'invalid input at frame {frame}')
        if len(pads) != 4 or any(not 0 <= v <= (32767 if i == 0 else 1023 if i == 1 else 511)
                                  for i, v in enumerate(pads)):
            p.error(f'invalid four-pad input at frame {frame}')
        rows.append(pads)
    expected = args.expected.read_bytes()
    if (not rows or not 1 <= args.audit_from <= len(rows) or not 0 <= args.shadow_limit < MISSING or
            len(expected) < 21 or expected[:17] != b'GA2-WORLD-STATE-2' or
            int.from_bytes(expected[17:21], 'little') != len(rows)):
        p.error('invalid audit range, shadow limit, or expected checkpoint')
    args.output.mkdir(parents=True, exist_ok=False)
    trace = bytearray()
    values = [[] for _ in range(4)]
    with tempfile.TemporaryDirectory(prefix='quartet-shadow-audit-') as temporary:
        save = Path(temporary) / 'end.state'
        env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
        env.update(GA2_STATE_STREAM='1', GA2_SAVE_STATE=str(save), GA2_SAVE_AFTER=str(len(rows)))
        guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
        try:
            for pads in rows:
                guest.step((pads[0] | 1024, *pads[1:]))
                state = State(guest.state_line)
                for pad in range(4):
                    shadow = state.objs.get(1 + 2 * pad)
                    y = shadow[2] if shadow else MISSING
                    if not 0 <= y <= MISSING:
                        raise ValueError(f'out-of-range shadow y: {y}')
                    values[pad].append(y)
                    trace.extend(struct.pack('<H', y))
        finally:
            guest.close()
        if not save.exists() or save.read_bytes() != expected:
            raise RuntimeError('boot replay did not match expected checkpoint')
    (args.output / 'shadow-y-u16le.bin').write_bytes(trace)
    stats = {}
    for pad, data in enumerate(values, 1):
        present = [v for v in data[args.audit_from - 1:] if v != MISSING]
        stats[str(pad)] = {'max_present_y': max(present) if present else None,
                           'outlier_intervals': intervals(data, args.audit_from, lambda y: y != MISSING and y > args.shadow_limit),
                           'missing_intervals': intervals(data, args.audit_from, lambda y: y == MISSING)}
    result = {'frames': len(rows), 'audit_from': args.audit_from, 'shadow_limit': args.shadow_limit,
              'frame_numbering': 'one-based, post-frame, four unsigned 16-bit little-endian Y values per frame in pad order',
              'missing_sentinel': MISSING, 'input_sha256': sha(args.inputs.read_bytes()),
              'checkpoint_sha256': sha(expected), 'executable_sha256': sha(args.exe.read_bytes()),
              'eeprom_sha256': sha(args.eeprom.read_bytes()), 'trace_sha256': sha(trace), 'players': stats,
              'qualification': 'Native shadow-coordinate outliers are provisional observations, not validated fall, landing, survival, or hardware oracles.'}
    (args.output / 'summary.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
