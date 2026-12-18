#!/usr/bin/env python3
"""Replay identical quartet opening inputs with independently selected practice locks.

This is a fixed-input comparison, not an assessment of the best strategy for
any lock setting. Screenshots and absent slot patterns are observations, not a
life/death classifier. Output directories must be new.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path

from audit_quartet_replay import missing_player_slots
from play_ga2 import Guest, ROOT, default_exe
from stress_native_play import save_png

LOCK_MODES = {'none': 0, 'magic': 2048, 'health': 4096, 'both': 6144}


def rewrite_words(line, locks, draw):
    if locks not in LOCK_MODES.values():
        raise ValueError('invalid lock mask')
    words = [int(word) for word in line.strip().split(',')]
    if len(words) != 4:
        raise ValueError('input line must contain four physical pads')
    words[0] = (words[0] & ~7168) | locks | (0 if draw else 1024)
    return tuple(words)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(name, locks, lines, output, exe, eeprom, stride, audit_from):
    directory = output / name
    directory.mkdir()
    end_state = directory / 'end.state'
    guest = Guest(eeprom.resolve(), exe.resolve(), state_stream=True,
                  environment=dict(os.environ, GA2_STATE_STREAM='1',
                                   GA2_SAVE_STATE=str(end_state.resolve()),
                                   GA2_SAVE_AFTER=str(len(lines))))
    missing_counts = Counter()
    first_missing = {}
    captures = []
    try:
        with (directory / 'inputs.txt').open('w', encoding='ascii') as log:
            for i, line in enumerate(lines):
                frame_no = i + 1
                draw = frame_no % stride == 0 or frame_no == len(lines)
                words = rewrite_words(line, locks, draw)
                log.write(','.join(map(str, words)) + '\n')
                frame = guest.step(words)
                if frame_no >= audit_from:
                    missing = missing_player_slots(guest.state_line)
                    missing_counts[missing] += 1
                    if missing and str(missing) not in first_missing:
                        first_missing[str(missing)] = frame_no
                if frame:
                    width, pixels = frame
                    path = directory / f'{frame_no}.png'
                    save_png(path, f'P6\n{width} 224\n255\n'.encode() + pixels)
                    captures.append(frame_no)
    finally:
        guest.close()
    if not end_state.is_file():
        raise RuntimeError(f'{name}: missing final checkpoint')
    return {'mode': name, 'lock_mask': locks, 'frames': len(lines),
            'input_sha256': sha256(directory / 'inputs.txt'),
            'state_sha256': sha256(end_state), 'capture_frames': captures,
            'missing_player_slot_counts': {str(k): v for k, v in sorted(missing_counts.items())},
            'first_missing': first_missing}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, default=ROOT / 'playtest-checkpoints/quartet/boot-to-settlement-inputs.txt')
    parser.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--frames', type=int, default=16000)
    parser.add_argument('--stride', type=int, default=4000)
    parser.add_argument('--audit-from', type=int, default=3201)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    if args.frames < 1 or args.stride < 1 or not 1 <= args.audit_from <= args.frames or args.workers < 1:
        parser.error('invalid frame, stride, audit start, or worker count')
    lines = args.inputs.read_text(encoding='ascii').splitlines()[:args.frames]
    if len(lines) != args.frames:
        parser.error('input stream shorter than requested frame count')
    args.output.mkdir(parents=True, exist_ok=False)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(replay, name, locks, lines, args.output, args.exe, args.eeprom,
                               args.stride, args.audit_from) for name, locks in LOCK_MODES.items()]
        results = [f.result() for f in futures]
    summary = {'source_sha256': sha256(args.inputs), 'eeprom_sha256': sha256(args.eeprom),
               'exe_sha256': sha256(args.exe), 'audit_from': args.audit_from,
               'qualification': 'fixed input only; populated slots do not prove life or control',
               'results': results}
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    main()
