#!/usr/bin/env python3
"""Stress checkpoint continuations with reproducible varied inputs, recording guest stops.

This is a stop-finder, not a survival, progression, or arcade-parity test.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MOVES = (0, 16, 32, 64, 64, 80, 96, 128, 144, 160)
ACTIONS = (0, 1, 1, 2, 3, 4)


def input_stream(seed, frames, players, locks=True):
    if frames < 1 or players not in (1, 4):
        raise ValueError('expected positive frames and one or four players')
    rng = random.Random(seed)
    pads = []
    for _ in range(players):
        values = []
        while len(values) < frames:
            move, action, span = rng.choice(MOVES), rng.choice(ACTIONS), rng.randint(30, 100)
            values.extend(move | (action if i % 22 < 6 else 0) for i in range(span))
        pads.append(values[:frames])
    return ''.join(','.join(str(pads[j][i] | (1024 | (6144 if locks else 0) if j == 0 else 0))
                            for j in range(players)) + '\n' for i in range(frames)).encode('ascii')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoints', nargs='+', type=Path)
    parser.add_argument('--exe', type=Path, default=ROOT / 'build/ga2_boot')
    parser.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    parser.add_argument('--seed', type=int, action='append', required=True)
    parser.add_argument('--frames', type=int, default=4000)
    parser.add_argument('--players', type=int, choices=(1, 4), default=1)
    parser.add_argument('--locks-off', action='store_true')
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--timeout', type=int, default=240)
    parser.add_argument('--output', type=Path, required=True, help='new output directory; failing inputs and diagnostics are kept here')
    args = parser.parse_args()
    if min(args.frames, args.jobs, args.timeout) < 1 or len(set(args.seed)) != len(args.seed):
        parser.error('frames, jobs and timeout must be positive; seeds must be unique')
    checkpoints = [path.resolve() for path in args.checkpoints]
    if len(set(checkpoints)) != len(checkpoints) or any(not p.is_file() for p in checkpoints):
        parser.error('checkpoints must exist and be unique')
    for path in (args.exe, args.eeprom, ROOT / 'build/program.bin',
                 ROOT / 'build/roms/ga2_tiles.bin', ROOT / 'build/roms/ga2_sprites.bin'):
        if not path.is_file():
            parser.error(f'missing {path}; build and prepare the game first')
    args.output.mkdir(parents=True, exist_ok=False)
    base_env = {key: value for key, value in os.environ.items() if not key.startswith('GA2_')}
    seeds = {seed: input_stream(seed, args.frames, args.players, not args.locks_off) for seed in args.seed}

    def run(item):
        number, (checkpoint, seed) = item
        data = seeds[seed]
        env = dict(base_env, GA2_LOAD_STATE=str(checkpoint), GA2_TRACE_STOP='1', GA2_TRACE_HANDLER_WRITES='1')
        try:
            result = subprocess.run([str(args.exe.resolve()), '--play-stream', '--eeprom', str(args.eeprom.resolve())],
                                    cwd=ROOT, env=env, input=data, capture_output=True, timeout=args.timeout)
            stdout, stderr, code, timed_out = result.stdout, result.stderr, result.returncode, False
        except subprocess.TimeoutExpired as error:
            stdout, stderr, code, timed_out = error.stdout or b'', error.stderr or b'', None, True
        # Each successfully suppressed frame emits one LF. Count only the
        # leading acknowledgements if the stream contains unexpected output.
        completed = len(stdout) - len(stdout.lstrip(b'\n'))
        ok = not timed_out and code == 0 and stdout == b'\n' * args.frames
        row = {'checkpoint': str(checkpoint), 'checkpoint_sha256': sha256(checkpoint.read_bytes()),
               'seed': seed, 'input_sha256': sha256(data), 'completed_frames': completed,
               'returncode': code, 'timeout': timed_out, 'status': 'completed' if ok else 'stopped'}
        if not ok:
            folder = args.output / f'case-{number:03d}'
            folder.mkdir()
            (folder / 'inputs.txt').write_bytes(data)
            (folder / 'stderr.txt').write_bytes(stderr)
            row['artifacts'] = folder.name
        print(f"{row['status']}: {checkpoint.name}, seed {seed}, {completed}/{args.frames} frames", flush=True)
        return row

    cases = [(p, seed) for p in checkpoints for seed in args.seed]
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        rows = list(pool.map(run, enumerate(cases)))
    summary = {'frames': args.frames, 'players': args.players, 'practice_locks': not args.locks_off,
               'executable_sha256': sha256(args.exe.read_bytes()), 'eeprom_sha256': sha256(args.eeprom.read_bytes()),
               'program_sha256': sha256((ROOT / 'build/program.bin').read_bytes()), 'cases': rows}
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n', encoding='utf-8')
    if any(row['status'] != 'completed' for row in rows):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
