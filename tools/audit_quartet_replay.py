#!/usr/bin/env python3
"""Replay a quartet input log from boot and audit player-associated slots.

The presence of slots 1, 3, 5 and 7 is only a presence signal: this does not
check their handlers or prove a living hero, a landing, or a complete game.
The final checkpoint is checked against a known state.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import tempfile

from play_ga2 import Guest, ROOT, default_exe


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def missing_player_slots(state_line):
    """Return absent player-associated slots, not a life or shadow-handler test."""
    head, delimiter, tail = state_line.partition('|')
    if not head.startswith('S ') or not delimiter:
        raise ValueError('invalid guest state line')
    slots = {int(item.split(':', 1)[0]) for item in tail.split()}
    return tuple(slot for slot in (1, 3, 5, 7) if slot not in slots)


def lock_flags(p1):
    """Return the independent magic and health practice-lock flags."""
    return bool(p1 & 2048), bool(p1 & 4096)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, default=ROOT / 'playtest-checkpoints/quartet/boot-to-settlement-inputs.txt')
    parser.add_argument('--expected', type=Path, default=ROOT / 'playtest-checkpoints/quartet/continuous-settlement.state')
    parser.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--audit-from', type=int, default=3201)
    args = parser.parse_args()
    with args.inputs.open(encoding='ascii') as source:
        lines = source.readlines()
    if not 1 <= args.audit_from <= len(lines):
        parser.error('audit start must be inside the replay')
    missing_counts = Counter()
    first_missing = {}
    late_start_frames, lock_off_frames = 0, 0
    magic_lock_frames, health_lock_frames = 0, 0
    with tempfile.TemporaryDirectory(prefix='quartet-audit-') as temporary:
        save = Path(temporary) / 'end.state'
        env = dict(os.environ, GA2_STATE_STREAM='1', GA2_SAVE_STATE=str(save), GA2_SAVE_AFTER=str(len(lines)))
        native = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
        try:
            for frame, line in enumerate(lines, 1):
                words = [int(word) for word in line.strip().split(',')]
                if len(words) != 4:
                    raise ValueError(f'frame {frame} does not contain four pads')
                magic_locked, health_locked = lock_flags(words[0])
                if not (magic_locked and health_locked):
                    lock_off_frames += 1
                magic_lock_frames += magic_locked
                health_lock_frames += health_locked
                if frame >= args.audit_from and any(word & 256 for word in words):
                    late_start_frames += 1
                # Rendering is suppressed only for the audit; final state equality checks this alteration.
                words[0] |= 1024
                native.step(tuple(words))
                if frame < args.audit_from:
                    continue
                missing = missing_player_slots(native.state_line)
                missing_counts[missing] += 1
                if missing and str(missing) not in first_missing:
                    first_missing[str(missing)] = frame
        finally:
            native.close()
        if not save.exists() or digest(save) != digest(args.expected):
            raise RuntimeError('replay did not reproduce the expected final state')
    result = {
        'frames': len(lines), 'input_sha256': digest(args.inputs),
        'final_state_sha256': digest(args.expected), 'audit_from': args.audit_from,
        'missing_player_slot_counts': {str(k): v for k, v in sorted(missing_counts.items())},
        'missing_slot_key_note': '() means no player-associated slots are missing',
        'first_missing': first_missing, 'late_start_frames': late_start_frames,
        'lock_off_frames': lock_off_frames,
        'lock_off_frames_note': 'frames with at least one lock off; not evidence that both are off',
        'magic_lock_frames': magic_lock_frames, 'health_lock_frames': health_lock_frames,
        'qualification': 'slot presence does not prove all heroes alive or a full-game clear',
    }
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
