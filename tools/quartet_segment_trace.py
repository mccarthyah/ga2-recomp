#!/usr/bin/env python3
"""Trace provisional quartet damage and counter bytes from a native checkpoint.

The endpoint must match exactly. This short segment trace complements, rather
than replaces, an independent boot replay. These bytes are not validated life,
landing, or hardware oracles.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading

from play_ga2 import Guest, ROOT, default_exe
from quartet_damage_trace import COUNTER_OFFSETS, DAMAGE_OFFSETS, read_frames, summarize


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
    offset = int.from_bytes(initial[17:21], 'little')
    try:
        rows = [tuple(map(int, line.split(b','))) for line in inputs.splitlines()]
        if not rows or any(len(row) != 4 or any(not 0 <= x <= (32767 if i == 0 else 1023 if i == 1 else 511)
                                                for i, x in enumerate(row)) for row in rows):
            raise ValueError
    except ValueError:
        p.error('invalid four-pad inputs')
    end = offset + len(rows)
    if len(expected) < 21 or expected[:17] != b'GA2-WORLD-STATE-2' or int.from_bytes(expected[17:21], 'little') != end:
        p.error('expected checkpoint frame does not match segment length')
    args.output.mkdir(parents=True, exist_ok=False)
    trace, errors = bytearray(), []
    offsets = DAMAGE_OFFSETS + COUNTER_OFFSETS
    with tempfile.TemporaryDirectory(prefix='ga2-segment-trace-') as directory:
        fifo, saved = Path(directory) / 'ram.fifo', Path(directory) / 'end.state'
        os.mkfifo(fifo)
        reader = threading.Thread(target=read_frames, args=(fifo, len(rows), trace, errors, offsets), daemon=True)
        reader.start()
        env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
        env.update(GA2_STATE_STREAM='1', GA2_LOAD_STATE=str(args.checkpoint.resolve()),
                   GA2_RAM_DUMP=f'{offset}:{end - 1}', GA2_RAM_DUMP_PATH=str(fifo),
                   GA2_SAVE_STATE=str(saved), GA2_SAVE_AFTER=str(end))
        guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
        try:
            for words in rows:
                guest.step((words[0] | 1024, *words[1:]))
        finally:
            guest.close()
        reader.join(30)
        if reader.is_alive() or errors or len(trace) != 8 * len(rows):
            raise RuntimeError(f'incomplete RAM trace: {errors or "reader timed out"}')
        if not saved.is_file() or saved.read_bytes() != expected:
            raise RuntimeError('segment replay did not match expected checkpoint')
    damage = b''.join(trace[i:i + 4] for i in range(0, len(trace), 8))
    counters = b''.join(trace[i + 4:i + 8] for i in range(0, len(trace), 8))
    (args.output / 'player-damage-bytes.bin').write_bytes(damage)
    (args.output / 'player-counters.bin').write_bytes(counters)
    summary = {'initial_frame': offset, 'end_frame': end, 'frame_numbering': 'one-based post-frame; transitions in summaries are one-based segment-relative',
               'initial_sha256': sha(initial), 'expected_sha256': sha(expected), 'input_sha256': sha(inputs),
               'executable_sha256': sha(args.exe.read_bytes()), 'eeprom_sha256': sha(args.eeprom.read_bytes()),
               'damage_sha256': sha(damage), 'counter_sha256': sha(counters),
               'players': summarize(damage, 1), 'counters': summarize(counters, 1),
               'qualification': 'Raw native candidate bytes are not a validated life, landing, or hardware oracle; endpoint matching does not prove a boot replay.'}
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(f'{offset + 1}–{end}: checkpoint verified; damage {sha(damage)}; counters {sha(counters)}')


if __name__ == '__main__':
    main()
