#!/usr/bin/env python3
"""Trace two candidate P1 fields in an exact checkpoint-loaded segment.

These native RAM fields are investigative signals, not validated identity,
liveness or control oracles. This is not an independent replay from boot.
A FIFO reads RAM without storing a 64 KiB dump for every frame.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading

from audit_solo_unlocked import read_inputs
from play_ga2 import Guest, ROOT, default_exe

RAM_SIZE = 0x10000
OFFSETS = (0xb412, 0x49fd)


def collect(pipe, count, output, errors):
    try:
        with pipe.open('rb', buffering=0) as stream:
            for frame in range(count):
                raw = bytearray()
                while len(raw) < RAM_SIZE:
                    chunk = stream.read(RAM_SIZE - len(raw))
                    if not chunk:
                        raise ValueError(f'RAM stream ended during segment frame {frame + 1}')
                    raw.extend(chunk)
                output.extend(raw[offset] for offset in OFFSETS)
    except (OSError, ValueError) as exc:
        errors.append(str(exc))


def summarize(data, start):
    if len(data) % len(OFFSETS):
        raise ValueError('incomplete player-field trace')
    fields = []
    for index, offset in enumerate(OFFSETS):
        values = data[index::len(OFFSETS)]
        changes = [[start + i + 1, value] for i, value in enumerate(values)
                   if i == 0 or value != values[i - 1]]
        fields.append({'work_ram_address': f'0x{0x200000 + offset:06x}',
                       'counts': dict(sorted(Counter(values).items())), 'transitions': changes})
    return fields


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs', type=Path, required=True, help='full boot stream to expected checkpoint')
    p.add_argument('--load', type=Path, required=True, help='start checkpoint on the same stream')
    p.add_argument('--expected', type=Path, required=True, help='checkpoint at end of full stream')
    p.add_argument('--output', type=Path, required=True, help='new output directory')
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    args = p.parse_args()
    words = read_inputs(args.inputs)
    begin = args.load.read_bytes()
    expected = args.expected.read_bytes()
    if (len(begin) < 21 or begin[:17] != b'GA2-WORLD-STATE-2' or
            len(expected) < 21 or expected[:17] != b'GA2-WORLD-STATE-2'):
        p.error('both checkpoints must be native v2')
    start = int.from_bytes(begin[17:21], 'little')
    if start >= len(words) or int.from_bytes(expected[17:21], 'little') != len(words):
        p.error('checkpoint frames must match the nonempty segment and full input stream')
    if not hasattr(os, 'mkfifo'):
        p.error('a POSIX FIFO is required')
    args.output.mkdir(parents=True, exist_ok=False)
    output = args.output.resolve()
    data, errors = bytearray(), []
    with tempfile.TemporaryDirectory(prefix='solo-fields-') as directory:
        fifo, state = Path(directory) / 'ram.fifo', Path(directory) / 'end.state'
        os.mkfifo(fifo)
        thread = threading.Thread(target=collect, args=(fifo, len(words) - start, data, errors), daemon=True)
        thread.start()
        env = {key: value for key, value in os.environ.items() if not key.startswith('GA2_')}
        env.update(GA2_STATE_STREAM='1', GA2_LOAD_STATE=str(args.load.resolve()),
                   GA2_RAM_DUMP=f'{start}:{len(words)-1}', GA2_RAM_DUMP_PATH=str(fifo),
                   GA2_SAVE_STATE=str(state), GA2_SAVE_AFTER=str(len(words)))
        guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
        try:
            for mask in words[start:]:
                guest.step(mask | 1024)
        finally:
            guest.close()
        thread.join(30)
        if thread.is_alive() or errors or len(data) != 2 * (len(words) - start):
            raise RuntimeError(f'incomplete RAM trace: {errors or "reader timed out"}')
        if not state.is_file() or state.read_bytes() != expected:
            raise RuntimeError('segment did not reproduce the expected checkpoint')
    (output / 'player-fields.bin').write_bytes(data)
    summary = {'start_frame': start, 'end_frame': len(words),
               'input_sha256': hashlib.sha256(args.inputs.read_bytes()).hexdigest(),
               'start_checkpoint_sha256': hashlib.sha256(begin).hexdigest(),
               'end_checkpoint_sha256': hashlib.sha256(expected).hexdigest(),
               'trace_sha256': hashlib.sha256(data).hexdigest(),
               'layout': 'two bytes per post-frame, at 0x20b412 and 0x2049fd',
               'fields': summarize(data, start),
               'qualification': 'Checkpoint-loaded segment; candidate fields are not validated identity or liveness.'}
    (output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(f'Traced {len(words) - start} frames and matched the expected checkpoint.')


if __name__ == '__main__':
    main()
