#!/usr/bin/env python3
"""Perturb a solo checkpoint replay, recording exact inputs and sampled RGB."""
import argparse
from pathlib import Path
import random

from probe_roster_progress import target_input
from probe_scene2 import State, courtyard_boss_input, guest, save_png
from stress_native_play import default_exe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('checkpoint', type=Path)
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--frames', type=int, default=8000)
    parser.add_argument('--seed', type=int, required=True)
    parser.add_argument('--locks-off', action='store_true')
    parser.add_argument('--exit-steering', action='store_true', help='favor Up+Right between the rope and West Gate')
    parser.add_argument('--center-gate', action='store_true', help='start at West Gate and center before moving up')
    args = parser.parse_args()
    with args.checkpoint.open('rb') as stream:
        header = stream.read(21)
    if header[:17] != b'GA2-WORLD-STATE-2' or len(header) != 21 or args.frames < 1:
        parser.error('expected a v2 checkpoint and positive frame count')
    offset = int.from_bytes(header[17:], 'little')
    args.output.mkdir(parents=True, exist_ok=True)
    save = (args.output / 'end.state').resolve()
    if save == args.checkpoint.resolve():
        parser.error('output checkpoint must differ from input')
    save.unlink(missing_ok=True)
    rng = random.Random(args.seed)
    g = guest(args, GA2_LOAD_STATE=str(args.checkpoint.resolve()), GA2_SAVE_STATE=str(save),
              GA2_SAVE_AFTER=str(offset + args.frames))
    state = None
    at_gate = args.center_gate
    try:
        with (args.output / 'inputs.txt').open('w', encoding='ascii') as log:
            for i in range(args.frames):
                mask = courtyard_boss_input(i, state)
                if not args.exit_steering and state and state.scroll != 192:
                    mask = target_input(i, state, handlers=(0x8424c, 0x7660e, 0x8a4e1, 0x72880),
                                        action=3, reach=17) & 255
                elif state and any(v[0] == 0x8a4e1 and v[-1] != 22 for v in state.objs.values()):
                    mask = target_input(i, state, handlers=(0x8424c, 0x8a4e1), action=3, reach=17) & 255
                if state and at_gate:
                    at_gate = state.scroll == 0
                    if at_gate:
                        mask = 128 if state.x > 162 else 64 if state.x < 150 else 32
                if i % 123 == 0:
                    span = rng.randint(5, 20)
                    variation = rng.choice((0, 1, 2, 4, 16, 32, 65, 130, 68, 96))
                if i % 123 < span:
                    mask = variation
                draw = i % 240 == 0 or i == args.frames - 1
                mask |= (0 if args.locks_off else 6144) | (0 if draw else 1024)
                log.write(f'{mask}\n')
                try:
                    result = g.step(mask)
                except RuntimeError as error:
                    parser.exit(1, f'seed {args.seed}, frame {offset+i+1}: {error}\n')
                state = State(g.state_line)
                if result:
                    w, rgb = result
                    save_png(args.output / f'{offset+i+1}.png', f'P6\n{w} 224\n255\n'.encode() + rgb)
    finally:
        g.close()
    if not save.is_file():
        parser.exit(1, 'Missing ending checkpoint\n')


if __name__ == '__main__':
    main()
