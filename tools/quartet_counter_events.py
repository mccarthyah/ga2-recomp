#!/usr/bin/env python3
"""Frame-align counter-decrement diagnostics from a separately instrumented core.

The instrumented executable must be built from tools/instrument_counter_decrement.py.
Events report that guest PC 0x101642 decremented a byte; they are not, alone,
a validated hardware death counter. The complete final checkpoint must match.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from play_ga2 import Guest, ROOT

PATTERN = re.compile(r'COUNTER_DEC ([0-9a-fA-F]{8}) ([0-9]+)')


def parse_event(line, frame):
    match = PATTERN.fullmatch(line)
    if not match or int(match.group(2)) > 255 or frame < 1:
        raise ValueError('invalid counter-decrement diagnostic')
    return {'frame': frame, 'address': f'0x{int(match.group(1), 16):08x}', 'old': int(match.group(2))}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs', required=True, type=Path)
    p.add_argument('--expected', required=True, type=Path)
    p.add_argument('--exe', required=True, type=Path, help='separate instrumented executable')
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--output', type=Path, required=True, help='new JSON output file')
    p.add_argument('--minimum-events', type=int, default=1,
                   help='require at least this many diagnostics (default 1; set 0 for a no-event route)')
    args = p.parse_args()
    rows = args.inputs.read_text(encoding='ascii').splitlines()
    state = args.expected.read_bytes()
    if (not rows or state[:17] != b'GA2-WORLD-STATE-2' or len(state) < 21 or
            int.from_bytes(state[17:21], 'little') != len(rows) or args.minimum_events < 0):
        p.error('expected checkpoint must match input length and minimum events must be nonnegative')
    events, other, pending, position = [], [], '', 0
    with tempfile.TemporaryDirectory(prefix='ga2-counter-events-') as temporary:
        end = Path(temporary) / 'end.state'
        env = {key: value for key, value in os.environ.items() if not key.startswith('GA2_')}
        env.update(GA2_STATE_STREAM='1', GA2_SAVE_STATE=str(end), GA2_SAVE_AFTER=str(len(rows)))
        guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
        try:
            for frame, row in enumerate(rows, 1):
                words = tuple(int(word) for word in row.split(','))
                if len(words) != 4:
                    raise ValueError(f'invalid pad input at frame {frame}')
                guest.step((words[0] | 1024, *words[1:]))
                end_pos = os.fstat(guest.errors.fileno()).st_size
                chunk = os.pread(guest.errors.fileno(), end_pos - position, position).decode('ascii')
                position = end_pos
                pending += chunk
                while '\n' in pending:
                    line, pending = pending.split('\n', 1)
                    if line.startswith('COUNTER_DEC '):
                        events.append(parse_event(line, frame))
                    elif line:
                        other.append({'frame': frame, 'line': line})
        finally:
            guest.close()
        if pending:
            raise RuntimeError('incomplete stderr diagnostic')
        if not end.is_file() or end.read_bytes() != state:
            raise RuntimeError('instrumented replay did not match the expected checkpoint')
        if len(events) < args.minimum_events:
            raise RuntimeError('too few counter events; verify the executable was instrumented')
    result = {'frames': len(rows), 'input_sha256': digest(args.inputs), 'checkpoint_sha256': digest(args.expected),
              'instrumented_executable_sha256': digest(args.exe), 'eeprom_sha256': digest(args.eeprom),
              'events': events, 'other_stderr': other,
              'qualification': 'Native instrumented code only; no independent hardware or deathless classification.'}
    with args.output.open('x', encoding='utf-8') as output:
        json.dump(result, output, indent=2)
        output.write('\n')
    print(f"{len(rows)} frames; checkpoint verified; {len(events)} decrement events")


if __name__ == '__main__':
    main()
