#!/usr/bin/env python3
"""Trace a short input sequence from a native checkpoint without calling scroll a clear."""
import argparse
import csv
from pathlib import Path

from probe_scene2 import LOCKS, State, guest
from stress_native_play import default_exe, save_png


def segment(value):
    """Parse FRAMES:MASK; masks contain player inputs only, not protocol flags."""
    try:
        frames, mask = (int(part, 0) for part in value.split(':'))
    except ValueError as exc:
        raise argparse.ArgumentTypeError('expected FRAMES:MASK') from exc
    if frames < 1 or not 0 <= mask < 256:
        raise argparse.ArgumentTypeError('expected positive frame count and an 8-bit player mask')
    return frames, mask


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('checkpoint', type=Path)
    parser.add_argument('segments', type=segment, nargs='+', metavar='FRAMES:MASK')
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--save-state', type=Path, help='save a native checkpoint after the final input')
    parser.add_argument('--stride', type=int, default=20, help='capture an RGB frame every N input frames')
    args = parser.parse_args()
    total = sum(frames for frames, _ in args.segments)
    if args.stride < 1 or total > 10000:
        parser.error('stride must be positive and the trace must be at most 10000 frames')
    if not args.checkpoint.is_file():
        parser.error(f'missing checkpoint: {args.checkpoint}')
    args.output.mkdir(parents=True, exist_ok=True)
    env = {'GA2_LOAD_STATE': str(args.checkpoint.resolve())}
    if args.save_state:
        with args.checkpoint.open('rb') as file:
            header = file.read(21)
        if len(header) != 21 or header[:17] != b'GA2-WORLD-STATE-2':
            parser.error('--save-state requires a version 2 checkpoint')
        if args.save_state.resolve() == args.checkpoint.resolve():
            parser.error('save path must differ from the input checkpoint')
        args.save_state.parent.mkdir(parents=True, exist_ok=True)
        args.save_state.unlink(missing_ok=True)
        env['GA2_SAVE_STATE'] = str(args.save_state.resolve())
        env['GA2_SAVE_AFTER'] = str(int.from_bytes(header[17:21], 'little') + total)
    native = guest(args, **env)
    try:
        with (args.output / 'trace.csv').open('w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(('frame', 'mask', 'screen_x', 'screen_y', 'lane', 'actor_state', 'scroll'))
            i = 0
            for frames, mask in args.segments:
                for _ in range(frames):
                    draw = i % args.stride == 0 or i == total - 1
                    frame = native.step(LOCKS | mask | (0 if draw else 1024))
                    state = State(native.state_line)
                    writer.writerow((i, mask, state.x, state.y, state.lane, state.state, state.scroll))
                    if frame is not None:
                        width, rgb = frame
                        save_png(args.output / f'frame-{i:05d}.png', f'P6\n{width} 224\n255\n'.encode() + rgb)
                    i += 1
    finally:
        native.close()
    if args.save_state and not args.save_state.is_file():
        raise RuntimeError(f'Native run did not write {args.save_state}')
    print(f'Wrote {total} input frames to {args.output / "trace.csv"}')


if __name__ == '__main__':
    main()
