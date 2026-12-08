#!/usr/bin/env python3
"""Trace four candidate player damage bytes during an exact native boot replay.

This reads work RAM only. Zero or a reset to a larger value is not, by itself,
a proven death, respawn, or uninterrupted-survival oracle. The fixed object
layout and checkpoint format are native-runtime details, not MAME/hardware
claims. A FIFO avoids storing 64 KiB of work RAM per frame.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading

from play_ga2 import Guest, ROOT, default_exe

RAM_SIZE = 0x10000
# Player body slots 0,2,4,6; damage-store operand is object +0x6c.
DAMAGE_OFFSETS = tuple(0xa0 + p * 0x140 + 0x6c for p in range(4))
# Candidate per-player counters, initialized and decremented by guest code.
COUNTER_OFFSETS = tuple(0xb430 + p * 0x100 for p in range(4))


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def summarize(trace, start):
    if not trace or len(trace) % 4 or not 1 <= start <= len(trace) // 4:
        raise ValueError('invalid four-byte trace or audit start')
    players = {}
    for pad in range(4):
        values = trace[pad::4]
        changes = [[index + 1, value] for index, value in enumerate(values)
                   if index == 0 or value != values[index - 1]]
        players[str(pad + 1)] = {
            'at_audit_start': values[start - 1], 'final': values[-1],
            'zero_frames_from_audit_start': sum(value == 0 for value in values[start - 1:]),
            'transitions': changes,
        }
    return players


def read_frames(pipe, frame_count, trace, errors, offsets=DAMAGE_OFFSETS):
    try:
        with pipe.open('rb', buffering=0) as source:
            for frame in range(1, frame_count + 1):
                data = bytearray()
                while len(data) < RAM_SIZE:
                    chunk = source.read(RAM_SIZE - len(data))
                    if not chunk:
                        raise ValueError(f'RAM stream ended during frame {frame}')
                    data.extend(chunk)
                trace.extend(data[offset] for offset in offsets)
    except (OSError, ValueError) as exc:
        errors.append(str(exc))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs', type=Path, required=True, help='exact four-pad timeline from boot')
    p.add_argument('--expected', type=Path, required=True, help='expected final native checkpoint')
    p.add_argument('--output', type=Path, required=True, help='new output directory')
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--audit-from', type=int, default=3201)
    p.add_argument('--counters', action='store_true', help='also trace four candidate player counters')
    args = p.parse_args()
    if not hasattr(os, 'mkfifo'):
        p.error('this probe requires a POSIX FIFO')
    rows = []
    for frame, line in enumerate(args.inputs.read_text(encoding='ascii').splitlines(), 1):
        try:
            words = tuple(int(word) for word in line.split(','))
        except ValueError:
            p.error(f'invalid input at frame {frame}')
        if len(words) != 4 or any(not 0 <= word <= (32767 if i == 0 else 1023 if i == 1 else 511)
                                  for i, word in enumerate(words)):
            p.error(f'invalid four-pad input at frame {frame}')
        rows.append(words)
    if not rows or not 1 <= args.audit_from <= len(rows):
        p.error('audit start must be within the input timeline')
    checkpoint = args.expected.read_bytes()
    if (checkpoint[:17] != b'GA2-WORLD-STATE-2' or len(checkpoint) < 21 or
            int.from_bytes(checkpoint[17:21], 'little') != len(rows)):
        p.error('expected checkpoint frame must match input length')
    args.output.mkdir(parents=True, exist_ok=False)
    dest = args.output.resolve()
    trace, errors = bytearray(), []
    offsets = DAMAGE_OFFSETS + COUNTER_OFFSETS if args.counters else DAMAGE_OFFSETS
    with tempfile.TemporaryDirectory(prefix='ga2-player-trace-') as temporary:
        temp = Path(temporary)
        fifo, state = temp / 'ram.fifo', temp / 'end.state'
        os.mkfifo(fifo)
        thread = threading.Thread(target=read_frames, args=(fifo, len(rows), trace, errors, offsets), daemon=True)
        thread.start()
        env = {key: value for key, value in os.environ.items() if not key.startswith('GA2_')}
        env.update(GA2_STATE_STREAM='1', GA2_RAM_DUMP=f'0:{len(rows)-1}', GA2_RAM_DUMP_PATH=str(fifo),
                   GA2_SAVE_STATE=str(state), GA2_SAVE_AFTER=str(len(rows)))
        guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
        try:
            for words in rows:
                guest.step((words[0] | 1024, *words[1:]))
        finally:
            guest.close()
        thread.join(30)
        if thread.is_alive() or errors or len(trace) != len(rows) * len(offsets):
            raise RuntimeError(f'incomplete RAM trace: {errors or "reader timed out"}')
        if not state.is_file() or state.read_bytes() != checkpoint:
            raise RuntimeError('boot replay did not match the expected checkpoint')
    if args.counters:
        damage = b''.join(trace[i:i + 4] for i in range(0, len(trace), 8))
        counters = b''.join(trace[i + 4:i + 8] for i in range(0, len(trace), 8))
    else:
        damage, counters = bytes(trace), None
    (dest / 'player-damage-bytes.bin').write_bytes(damage)
    if counters is not None:
        (dest / 'player-counters.bin').write_bytes(counters)
    summary = {
        'frames': len(rows), 'audit_from': args.audit_from,
        'frame_numbering': 'one-based, post-frame; four consecutive bytes per frame, pads 1 through 4',
        'work_ram_addresses': [f'0x{0x200000 + offset:06x}' for offset in DAMAGE_OFFSETS],
        'input_sha256': sha256(args.inputs.read_bytes()), 'checkpoint_sha256': sha256(checkpoint),
        'executable_sha256': sha256(args.exe.read_bytes()), 'eeprom_sha256': sha256(args.eeprom.read_bytes()),
        'trace_sha256': sha256(damage), 'players': summarize(damage, args.audit_from),
        'qualification': 'Raw candidate damage bytes and counters, not validated life counts or proof of survival, respawn, landing or hardware equivalence.',
    }
    if counters is not None:
        summary.update(counter_addresses=[f'0x{0x200000 + offset:06x}' for offset in COUNTER_OFFSETS],
                       counter_trace_sha256=sha256(counters), counters=summarize(counters, args.audit_from))
    (dest / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(f"{len(rows)} frames; checkpoint verified; damage trace SHA-256 {summary['trace_sha256']}")


if __name__ == '__main__':
    main()
