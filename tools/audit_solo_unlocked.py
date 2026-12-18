#!/usr/bin/env python3
"""Replay and audit a recorded single-pad, no-practice-lock run from boot.

Checkpoint equality establishes reproducibility, not an ending or a live hero.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'playtest-checkpoints/solo/stern/unlocked-opening'


def read_inputs(path):
    data = path.read_bytes()
    if not data or not data.endswith(b'\n'):
        raise ValueError('expected newline-terminated input frames')
    words = []
    for i, line in enumerate(data.splitlines(), 1):
        if not line or not line.isdigit():
            raise ValueError(f'frame {i}: expected one decimal P1 mask')
        mask = int(line)
        if mask > 32767 or mask & 6144:
            raise ValueError(f'frame {i}: unsupported P1 mask or practice lock enabled')
        words.append(mask)
    return words


def program_for_cwd(cwd):
    """Locate the image loaded by the native executable relative to its cwd."""
    program = cwd.resolve() / 'build/program.bin'
    if not program.is_file():
        raise FileNotFoundError(f'program image not found in runtime working directory: {program}')
    return program


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs', type=Path, default=DEFAULT / 'inputs.txt')
    p.add_argument('--expected', type=Path, default=DEFAULT / 'frame-6000.state')
    p.add_argument('--exe', type=Path, default=ROOT / 'build/ga2_boot')
    p.add_argument('--cwd', type=Path, default=ROOT, help='runtime directory containing build/program.bin and ROM data')
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--timeout', type=int, default=180)
    args = p.parse_args()
    words = read_inputs(args.inputs)
    expected = args.expected.read_bytes()
    if expected[:17] != b'GA2-WORLD-STATE-2' or int.from_bytes(expected[17:21], 'little') != len(words):
        p.error('expected a v2 checkpoint at the exact input frame count')
    if args.timeout < 1:
        p.error('timeout must be positive')
    program = program_for_cwd(args.cwd)
    # Bit 10 only controls frame output; suppress rendering during audit.
    stream = ''.join(f'{word | 1024}\n' for word in words).encode('ascii')
    env = {key: value for key, value in os.environ.items() if not key.startswith('GA2_')}
    with tempfile.TemporaryDirectory(prefix='ga2-unlocked-solo-') as temporary:
        end = Path(temporary) / 'end.state'
        env.update(GA2_SAVE_STATE=str(end), GA2_SAVE_AFTER=str(len(words)))
        result = subprocess.run([str(args.exe.resolve()), '--play-stream', '--eeprom', str(args.eeprom.resolve())],
                                cwd=args.cwd.resolve(), input=stream, env=env, capture_output=True, timeout=args.timeout)
        if result.returncode or result.stdout != b'\n' * len(words):
            raise RuntimeError(f'guest did not complete the input stream (exit {result.returncode}):\n'
                               + result.stderr.decode(errors='replace')[-6000:])
        if not end.is_file() or end.read_bytes() != expected:
            raise RuntimeError('final checkpoint differs from the recorded state')
    sha = lambda data: hashlib.sha256(data).hexdigest()
    print(json.dumps({'frames': len(words), 'inputs_sha256': sha(args.inputs.read_bytes()),
                      'end_state_sha256': sha(expected), 'program_sha256': sha(program.read_bytes()),
                      'eeprom_sha256': sha(args.eeprom.read_bytes()),
                      'health_lock_frames': sum(bool(x & 4096) for x in words),
                      'magic_lock_frames': sum(bool(x & 2048) for x in words),
                      'coin_held_frames': sum(bool(x & 512) for x in words),
                      'start_held_frames': sum(bool(x & 256) for x in words),
                      'qualification': 'Checkpoint equality alone does not establish survival, progression, or an ending.'}, indent=2))


if __name__ == '__main__':
    main()
