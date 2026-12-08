#!/usr/bin/env python3
"""Paired P1 action controls at a native checkpoint with no practice locks.

Only pad 1 is pulsed; the other pads remain neutral. Captured bytes are the
candidate damage-store fields, not a complete health, life, or jump oracle.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import tempfile
import threading

from play_ga2 import Guest, ROOT, default_exe
from quartet_damage_trace import read_frames, sha256, summarize
from stress_native_play import save_png


def inputs_for(action, frames):
    if action not in (0, 1, 2, 3) or frames < 1:
        raise ValueError('invalid action or frame count')
    return [((action if i % 18 < 7 else 0) | (0 if i == frames - 1 else 1024), 0, 0, 0)
            for i in range(frames)]


def trial(args, action, start, out):
    dest = out / str(action)
    dest.mkdir()
    rows = inputs_for(action, args.frames)
    input_data = ''.join(','.join(map(str, row)) + '\n' for row in rows).encode('ascii')
    (dest / 'inputs.txt').write_bytes(input_data)
    trace, errors = bytearray(), []
    with tempfile.TemporaryDirectory(prefix='ga2-action-trace-') as temporary:
        fifo = Path(temporary) / 'ram.fifo'
        os.mkfifo(fifo)
        thread = threading.Thread(target=read_frames, args=(fifo, args.frames, trace, errors), daemon=True)
        thread.start()
        env = {key: value for key, value in os.environ.items() if not key.startswith('GA2_')}
        env.update(GA2_STATE_STREAM='1', GA2_LOAD_STATE=str(args.checkpoint.resolve()),
                   GA2_SAVE_STATE=str(dest / 'end.state'), GA2_SAVE_AFTER=str(start + args.frames),
                   GA2_RAM_DUMP=f'{start}:{start + args.frames - 1}', GA2_RAM_DUMP_PATH=str(fifo))
        guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
        image = None
        try:
            for row in rows:
                image = guest.step(row)
        finally:
            guest.close()
        thread.join(30)
        if thread.is_alive() or errors or len(trace) != args.frames * 4 or image is None:
            raise RuntimeError(f'incomplete action trial {action}: {errors or "RAM or RGB stream incomplete"}')
    width, pixels = image
    save_png(dest / 'end.png', f'P6\n{width} 224\n255\n'.encode() + pixels)
    (dest / 'damage-bytes.bin').write_bytes(trace)
    state = (dest / 'end.state').read_bytes()
    if state[:17] != b'GA2-WORLD-STATE-2' or int.from_bytes(state[17:21], 'little') != start + args.frames:
        raise RuntimeError('missing or invalid trial endpoint checkpoint')
    return {'action': action, 'input_sha256': sha256(input_data), 'state_sha256': sha256(state),
            'image_sha256': sha256((dest / 'end.png').read_bytes()), 'trace_sha256': sha256(trace),
            'candidate_byte_transitions': summarize(trace, 1)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True, help='new output directory')
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--frames', type=int, default=900)
    args = p.parse_args()
    if not hasattr(os, 'mkfifo'):
        p.error('this probe requires a POSIX FIFO')
    header = args.checkpoint.read_bytes()[:21]
    if len(header) != 21 or header[:17] != b'GA2-WORLD-STATE-2' or not 1 <= args.frames <= 10000:
        p.error('invalid v2 checkpoint or frame count')
    start = int.from_bytes(header[17:21], 'little')
    args.output.mkdir(parents=True, exist_ok=False)
    out = args.output.resolve()
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda action: trial(args, action, start, out), (0, 1, 2, 3)))
    summary = {'checkpoint_sha256': sha256(args.checkpoint.read_bytes()), 'start_frame': start,
               'frames': args.frames, 'executable_sha256': sha256(args.exe.read_bytes()),
               'eeprom_sha256': sha256(args.eeprom.read_bytes()),
               'actions': {'0': 'neutral', '1': 'attack', '2': 'jump', '3': 'attack and jump'},
               'pulse': 'seven frames on, eleven off; only P1, with no movement, no locks and no Start',
               'qualification': 'Raw candidate damage bytes and sampled RGB; not proof of an executed move, life status, landing or hardware behavior.',
               'results': results}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    print(f'{len(results)} action trials from frame {start}; {args.frames} frames each')


if __name__ == '__main__':
    main()
