#!/usr/bin/env python3
"""Recreate the exact native --play-stream inputs recorded in a jump matrix."""
import argparse
import hashlib
import json
from pathlib import Path

from jump_sweep import words


def materialize(matrix, identity):
    matches = [case for case in matrix['results'] if case['id'] == identity]
    if len(matches) != 1:
        raise ValueError('expected exactly one matching case')
    case = matches[0]
    segments = case['segments']
    if not segments or any(not isinstance(pair, list) or len(pair) != 2 or
            not all(type(x) is int for x in pair) or not 1 <= pair[0] <= 10000 or not 0 <= pair[1] <= 255
            for pair in segments):
        raise ValueError('invalid input segments')
    if sum(length for length, _ in segments) > 100000:
        raise ValueError('input sequence too long')
    if matrix['practice_locks'] not in ('on', 'off'):
        raise ValueError('invalid lock mode')
    scenario = matrix['description']
    frames = words(segments, 6144 if matrix['practice_locks'] == 'on' else 0,
                   scenario['physical_pad'], scenario.get('mirror_pads', ()))
    # A native stop records the failing input too, but no later inputs.
    limit = case['completed_frames'] + (case['status'] == 'native_stop')
    data = b''.join((','.join(map(str, pads)) + '\n').encode('ascii') for i, pads in enumerate(frames) if i < limit)
    if hashlib.sha256(data).hexdigest() != case['inputs_sha256']:
        raise ValueError('reconstructed input hash does not match the recorded stream')
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('matrix', type=Path)
    parser.add_argument('case')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        matrix = json.loads(args.matrix.read_text(encoding='utf-8'))
        data = materialize(matrix, args.case)
        if args.output.resolve() == args.matrix.resolve(): raise ValueError('output must not overwrite the matrix')
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(data)
        print(f'Wrote {len(data.splitlines())} verified input frames to {args.output}')
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as error:
        parser.exit(1, f'jump replay: {error}\n')

if __name__ == '__main__':
    main()
