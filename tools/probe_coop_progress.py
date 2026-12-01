#!/usr/bin/env python3
"""Probe locked couch co-op runs with exact input logs and RGB checkpoints."""
import argparse
from itertools import chain, repeat
from pathlib import Path

from probe_four_player import four_player_route
from probe_scene2 import State, guest, save_png
from stress_native_play import default_exe, practice_clear_route
from find_go_prompt import find_go_prompts
from trace_checkpoint import segment


def aim(state, player, frame, *, wide=False, live=False, reach=24, extra=()):
    """Steer each joined pad from its own actor, not P1's position."""
    actor = state.objs.get(1 + 2 * player) if state else None
    if actor is None:
        return 64
    _, x, _, lane, _ = actor
    foes = [(ex, el) for slot, (handler, ex, _, el, status) in state.objs.items()
            if slot >= 8 and handler in (0x72880, 0x7660e, 0x86fe6, 0x8424c, 0x85830) + extra
            and status not in ((22, 49) if live else (22,))
            and (
                -80 <= ex <= 400 if wide or live else -48 <= ex <= 368
            )]
    phase = frame + 5 * player
    if not foes:
        return 64 | (3 if phase % 24 < 7 else 0)
    ex, el = min(foes, key=lambda pos: abs(pos[0] - x) + abs(pos[1] - lane))
    dx, dl = ex - x, el - lane
    move = 32 if dl < -7 else 16 if dl > 7 else 0
    if abs(dx) > reach or (phase % 24 < 4 and abs(dx) > 5):
        move |= 64 if dx > 0 else 128
    return move | (4 if (frame + 61 * player) % 330 < 6 else 3 if phase % 24 < 7 else 0)


def lane_input(state, player, frame, target):
    actor = state.objs.get(1 + 2 * player) if state else None
    lane = actor[3] + 5 if actor else target
    phase = frame + 4 * player
    return (64 | (32 if lane > target + 4 else 16 if lane < target - 4 else 0)
            | (4 if (frame + 47 * player) % 300 < 6 else 3 if phase % 24 < 6 else 0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('players', type=int, choices=(2, 3, 4))
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--frames', type=int, default=16000)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reach', type=int, default=24)
    parser.add_argument('--direction', type=int, choices=(16, 32, 64, 80, 96, 128), default=64)
    parser.add_argument('--target', type=lambda value: int(value, 16), action='append', default=[])
    parser.add_argument('--lane', type=int, default=216)
    parser.add_argument('--stride', type=int, default=900)
    parser.add_argument('--segment', type=segment, action='append',
                        help='apply FRAMES:MASK to every joined pad from a checkpoint; repeatable')
    parser.add_argument('--load', type=Path)
    parser.add_argument('--policy', choices=('practice', 'forward', 'up', 'up-quiet', 'aim', 'aim-wide', 'aim-live', 'center-up', 'lane'), default='practice')
    args = parser.parse_args()
    if args.frames < 1 or args.stride < 1:
        parser.error('--frames and --stride must be positive')
    if args.segment:
        if not args.load:
            parser.error('--segment requires --load')
        args.frames = sum(frames for frames, _ in args.segment)
    fixed = chain.from_iterable(repeat(mask, frames) for frames, mask in args.segment or ())
    root = args.output
    root.mkdir(parents=True, exist_ok=True)
    save = root / 'end.state'
    offset = 0
    env = {}
    if args.load:
        with args.load.open('rb') as stream:
            header = stream.read(21)
        if len(header) != 21 or header[:17] != b'GA2-WORLD-STATE-2' or save.resolve() == args.load.resolve():
            parser.error('--load requires a v2 checkpoint distinct from the output')
        offset = int.from_bytes(header[17:], 'little')
        env['GA2_LOAD_STATE'] = str(args.load.resolve())
    save.unlink(missing_ok=True)
    g = guest(args, GA2_SAVE_STATE=str(save.resolve()), GA2_SAVE_AFTER=str(offset + args.frames), **env)
    boot = four_player_route(3201)
    practice = iter(practice_clear_route(args.frames + 850, forward_jumps=True))
    for _ in range(850):
        next(practice)
    aimed = args.policy in ('aim', 'aim-wide', 'aim-live')
    state = None
    try:
        with (root / 'inputs.txt').open('w', encoding='ascii') as log:
            for i in range(args.frames):
                if not args.load and i < 3201:
                    pads = next(boot)[:args.players]
                elif args.segment:
                    pads = (next(fixed),) * args.players
                elif args.policy == 'practice':
                    mask = next(practice) & 255
                    pads = (mask,) * args.players
                elif aimed:
                    pads = tuple(aim(state, p, i, wide=args.policy == 'aim-wide',
                                     live=args.policy == 'aim-live', reach=args.reach, extra=tuple(args.target)) for p in range(args.players))
                elif args.policy == 'up-quiet':
                    pads = (32,) * args.players
                elif args.policy == 'lane':
                    pads = tuple(lane_input(state, p, i, args.lane) for p in range(args.players))
                elif args.policy == 'center-up':
                    pads = tuple((128 if a[1] > 190 else 64 if a[1] < 145 else 32)
                                 if (a := state.objs.get(1 + 2 * p) if state else None) else 32
                                 for p in range(args.players))
                else:
                    direction = 32 if args.policy == 'up' else args.direction
                    pads = tuple(direction | (4 if (i + 47 * p) % 300 < 6 else
                                 3 if (i + 4 * p) % 24 < 6 else 0) for p in range(args.players))
                draw = i in (3200, args.frames - 1) or i % args.stride == 0
                pads = (pads[0] | 6144 | (0 if draw else 1024), *pads[1:])
                pads += (0,) * (4 - len(pads))
                log.write(','.join(map(str, pads)) + '\n')
                try:
                    frame = g.step(pads)
                except RuntimeError as error:
                    parser.exit(1, f'{args.players}P frame {offset + i + 1}: {error}\n')
                if frame or aimed or args.policy in ('lane', 'center-up'):
                    state = State(g.state_line)
                if frame:
                    w, rgb = frame
                    go = sorted({d for _, _, d in find_go_prompts(w, rgb)})
                    actors = [p + 1 for p in range(args.players) if 1 + 2 * p in state.objs]
                    save_png(root / f'{offset+i+1:06d}.png', f'P6\n{w} 224\n255\n'.encode() + rgb)
                    print(f'{args.players}P {offset+i+1}: x={state.x} lane={state.lane} scroll={state.scroll} actors={actors} GO={go}', flush=True)
    finally:
        g.close()
    if not save.is_file():
        parser.exit(1, 'Guest did not save the requested checkpoint\n')


if __name__ == '__main__':
    main()
