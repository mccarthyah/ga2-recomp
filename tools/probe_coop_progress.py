#!/usr/bin/env python3
"""Probe couch co-op runs with exact input logs and RGB checkpoints."""
import argparse
from itertools import chain, repeat
from pathlib import Path

from probe_four_player import four_player_route
from probe_scene2 import State, guest, save_png
from stress_native_play import default_exe, practice_clear_route
from find_go_prompt import CaveSteering, find_go_prompts


def pad_segment(value):
    """Parse FRAMES:MASK[,MASK...] with one common mask or one per pad."""
    try:
        duration, masks = value.split(':', 1)
        frames = int(duration, 0)
        pads = tuple(int(item, 0) for item in masks.split(','))
        if frames < 1 or not 1 <= len(pads) <= 4 or any(not 0 <= m < 512 for m in pads):
            raise ValueError
        return frames, pads
    except ValueError as exc:
        raise argparse.ArgumentTypeError('expected positive FRAMES:MASK[,MASK...] with 9-bit pad masks (including Start)') from exc


def avatar_lane(state, player, fallback):
    """Read ground depth, not the shadow depth biased by terrain elevation."""
    if state is None:
        return fallback
    if player == 0:
        return state.lane
    avatar = state.objs.get(2 * player)
    return avatar[3] if avatar else fallback


def aim(state, player, frame, *, wide=False, live=False, reach=24, extra=(), only=False,
        native_lane=False, attack=3, use_magic=True, max_target_x=None):
    """Steer each joined pad from its own actor, not P1's position."""
    actor = state.objs.get(1 + 2 * player) if state else None
    if actor is None:
        return 64
    _, x, _, lane, _ = actor
    if native_lane:
        lane = avatar_lane(state, player, lane)
    foes = [(ex, el) for slot, (handler, ex, _, el, status) in state.objs.items()
            if slot >= 8 and handler in (extra if only else (0x72880, 0x7660e, 0x86fe6, 0x8424c, 0x85830) + extra)
            and status not in ((22, 49) if live else (22,))
            and (max_target_x is None or ex <= max_target_x)
            and (
                -80 <= ex <= 400 if wide or live else -48 <= ex <= 368
            )]
    phase = frame + 5 * player
    if not foes:
        return 64 | (attack if phase % 24 < 7 else 0)
    ex, el = min(foes, key=lambda pos: abs(pos[0] - x) + abs(pos[1] - lane))
    dx, dl = ex - x, el - lane
    move = 32 if dl < -7 else 16 if dl > 7 else 0
    if abs(dx) > reach or (phase % 24 < 4 and abs(dx) > 5):
        move |= 64 if dx > 0 else 128
    return move | (4 if use_magic and (frame + 61 * player) % 330 < 6 else attack if phase % 24 < 7 else 0)


def lane_input(state, player, frame, target, *, native_lane=False):
    actor = state.objs.get(1 + 2 * player) if state else None
    lane = actor[3] + 5 if actor else target
    if native_lane:
        lane = avatar_lane(state, player, lane)
    phase = frame + 4 * player
    return (64 | (32 if lane > target + 4 else 16 if lane < target - 4 else 0)
            | (4 if (frame + 47 * player) % 300 < 6 else 3 if phase % 24 < 6 else 0))


def pickup_inputs(state, players, frame):
    """Use Attack without Jump near settled drops, away from the right edge."""
    drops = [(x, lane) for handler, x, _, lane, _ in state.objs.values()
             if handler == 0x653a8 and 6 <= x <= 226 and lane <= 266] if state else []
    if not drops:
        return (0,) * len(players)
    masks = []
    for p in players:
        _, x, _, lane, _ = state.objs.get(2 * p + 1, (0, 80, 0, 216, 0))
        lane = avatar_lane(state, p, lane)
        target_x, target_lane = min(drops, key=lambda item: abs(item[0] - x) + abs(item[1] - lane))
        dx, dl = target_x - x, target_lane - lane
        if abs(dx) < 12 and abs(dl) < 12 and frame % 18 == 0:
            masks.append(1)
        else:
            masks.append((128 if dx < -4 else 64 if dx > 4 else 0)
                         | (32 if dl < -4 else 16 if dl > 4 else 0))
    return tuple(masks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('players', type=int, choices=(1, 2, 3, 4))
    parser.add_argument('--pads', type=lambda v: tuple(map(int, v.split(','))),
                        help='active physical pads in the 4P cabinet (e.g. 1,3)')
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--frames', type=int, default=16000)
    parser.add_argument('--locks', type=int, choices=(0, 2048, 4096, 6144), default=6144,
                        help='practice lock bitmask: none 0, magic 2048, health 4096, both 6144 (default)')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reach', type=int, default=24)
    parser.add_argument('--direction', type=int, choices=(16, 32, 64, 80, 96, 128), default=64)
    parser.add_argument('--action', type=int, choices=range(8), help='override forward action with a pulse every 18 frames')
    parser.add_argument('--aim-attack', type=int, choices=(1, 2, 3), default=3,
                        help='action pulsed by aim policies (1: ground attack, 2: jump, 3: both)')
    parser.add_argument('--no-magic', action='store_true',
                        help='disable the periodic automatic spell in aim policies')
    parser.add_argument('--target', type=lambda value: int(value, 16), action='append', default=[])
    parser.add_argument('--only-targets', action='store_true', help='aim exclusively at the supplied handlers')
    parser.add_argument('--lane', type=int, default=216)
    parser.add_argument('--native-lane', action='store_true',
                        help='with lane or aim policies, use avatar ground depth instead of shadow depth')
    parser.add_argument('--center-x', type=int, help='center pads within eight pixels of this x before Up')
    parser.add_argument('--fall-y', type=int,
                        help='abort if a selected shadow reaches this screen y (platforming probes)')
    parser.add_argument('--trace-actors', action='store_true', help='print per-pad positions at RGB samples')
    parser.add_argument('--stride', type=int, default=900)
    parser.add_argument('--segment', type=pad_segment, action='append',
                        help='apply FRAMES:MASK[,MASK...] from a checkpoint; repeatable')
    parser.add_argument('--cave-go', action='store_true',
                        help='from a cave approach checkpoint, steer all active pads on visual Up/Right GO')
    parser.add_argument('--load', type=Path)
    parser.add_argument('--policy', choices=('practice', 'forward', 'up', 'up-quiet', 'aim', 'aim-wide', 'aim-live', 'center-up', 'lane', 'pickup'), default='practice')
    args = parser.parse_args()
    pads_one = args.pads if args.pads is not None else tuple(range(1, args.players + 1))
    if (len(pads_one) != args.players or tuple(sorted(set(pads_one))) != pads_one
            or any(p not in range(1, 5) for p in pads_one)):
        parser.error('--pads must list one distinct physical pad per player in ascending order')
    slots = tuple(p - 1 for p in pads_one)
    if args.fall_y is not None and args.fall_y <= 224:
        parser.error('--fall-y must be below the visible screen (greater than 224)')
    if args.frames < 1 or args.stride < 1:
        parser.error('--frames and --stride must be positive')
    if args.native_lane and (args.policy not in ('lane', 'aim', 'aim-wide', 'aim-live') or args.segment):
        parser.error('--native-lane requires a lane or aim policy without --segment')
    if args.policy == 'pickup' and (not args.load or args.segment or args.cave_go):
        parser.error('--policy pickup requires --load and cannot be combined with --segment or --cave-go')
    if args.cave_go and (not args.load or args.segment):
        parser.error('--cave-go requires --load and cannot override --segment')
    if args.segment:
        if not args.load:
            parser.error('--segment requires --load')
        args.frames = sum(frames for frames, _ in args.segment)
    if any(len(pads) not in (1, args.players) for _, pads in args.segment or ()):
        parser.error('--segment requires one common mask or one mask per joined pad')
    fixed = chain.from_iterable(repeat(mask, frames) for frames, mask in args.segment or ())
    root = args.output
    root.mkdir(parents=True, exist_ok=True)
    save = root / 'end.state'
    offset = 0
    env = {'GA2_STATE_ALL_OBJECTS': '1'} if args.policy == 'pickup' else {}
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
    steering = CaveSteering(start=0, stride=12, phase=0, follow_right=True) if args.cave_go else None
    state = None
    try:
        with (root / 'inputs.txt').open('w', encoding='ascii') as log:
            for i in range(args.frames):
                if not args.load and i < 3201:
                    opening = next(boot)
                    pads = tuple(opening[p] for p in slots)
                    # Without P1, start together: staggered Starts left only
                    # the first requested pad active in the native opening.
                    if slots[0] != 0 and 1400 <= i < 2400:
                        j = i - 1400
                        join = (256 if j % 32 < 8 else 1 if j % 32 < 16 else 0)
                        pads = ((join if 100 <= j < 900 else 0),) * args.players
                elif args.segment:
                    pads = next(fixed)
                    if len(pads) == 1:
                        pads *= args.players
                elif args.policy == 'practice':
                    mask = next(practice) & 255
                    pads = (mask,) * args.players
                elif aimed:
                    pads = tuple(aim(state, p, i, wide=args.policy == 'aim-wide',
                                     live=args.policy == 'aim-live', reach=args.reach, extra=tuple(args.target),
                                     only=args.only_targets, attack=args.aim_attack, native_lane=args.native_lane,
                                     use_magic=not args.no_magic) for p in slots)
                elif args.policy == 'pickup':
                    pads = pickup_inputs(state, slots, i)
                elif args.policy == 'up-quiet':
                    pads = (32,) * args.players
                elif args.policy == 'lane':
                    pads = tuple(lane_input(state, p, i, args.lane, native_lane=args.native_lane)
                                 for p in slots)
                elif args.policy == 'center-up':
                    left, right = (145, 190) if args.center_x is None else (args.center_x - 8, args.center_x + 8)
                    pads = tuple((128 if a[1] > right else 64 if a[1] < left else 32)
                                 if (a := state.objs.get(1 + 2 * p) if state else None) else 32
                                 for p in slots)
                else:
                    direction = 32 if args.policy == 'up' else args.direction
                    pads = tuple(direction | (4 if (i + 47 * p) % 300 < 6 else
                                 3 if (i + 4 * p) % 24 < 6 else 0) for p in slots)
                    if args.action is not None:
                        pads = (direction | (args.action if i % 18 < 7 else 0),) * args.players
                if steering and steering.trigger_frame is not None:
                    pads = (steering.input(i, 0) & 255,) * args.players
                capture = i in (3200, args.frames - 1) or i % args.stride == 0
                sample_go = steering is not None and steering.samples(i)
                draw = capture or sample_go
                words = [0] * 4
                for p, mask in zip(slots, pads):
                    words[p] = mask
                if not args.load and i < 2400:
                    # Cabinet controls and shared coin stay on physical P1.
                    words[0] |= opening[0] & (512 | 8192 | 16384)
                words[0] = (words[0] & ~6144) | args.locks | (0 if draw else 1024)
                pads = tuple(words)
                log.write(','.join(map(str, pads)) + '\n')
                try:
                    frame = g.step(pads)
                except RuntimeError as error:
                    parser.exit(1, f'{args.players}P frame {offset + i + 1}: {error}\n')
                if frame or aimed or args.fall_y is not None or args.policy in ('lane', 'center-up', 'pickup'):
                    state = State(g.state_line)
                if args.fall_y is not None:
                    for p in slots:
                        shadow = state.objs.get(1 + 2 * p)
                        if shadow and shadow[2] >= args.fall_y:
                            save.unlink(missing_ok=True)
                            parser.exit(1, f'Frame {offset + i + 1}: pad {p + 1} '
                                           f'shadow y={shadow[2]} reached fall cutoff {args.fall_y}\n')
                if frame:
                    w, rgb = frame
                    matches = list(find_go_prompts(w, rgb))
                    if sample_go:
                        before = (steering.trigger_frame, steering.right_frame)
                        steering.observe_matches(i, matches)
                        after = (steering.trigger_frame, steering.right_frame)
                        for direction, old, new in zip(('up', 'right'), before, after):
                            if old != new:
                                print(f'Cave GO {direction}: frame {offset + new + 1}', flush=True)
                    if not capture:
                        continue
                    go = sorted({d for _, _, d in matches})
                    actors = [p + 1 for p in slots if 1 + 2 * p in state.objs]
                    save_png(root / f'{offset+i+1:06d}.png', f'P6\n{w} 224\n255\n'.encode() + rgb)
                    lead = state.objs.get(1 + 2 * slots[0])
                    position = (f'x={state.x} lane={state.lane}' if slots[0] == 0 else
                                f'pad{pads_one[0]} x={lead[1]} lane={avatar_lane(state, slots[0], lead[3])}' if lead else
                                f'pad{pads_one[0]} position unavailable')
                    print(f'{args.players}P {offset+i+1}: {position} '
                          f'scroll={state.scroll} actors={actors} GO={go}', flush=True)
                    if args.trace_actors:
                        positions = {p: state.objs[2 * p - 1][1:4] for p in actors}
                        print(f'  shadow screen x/y and depth: {positions}', flush=True)
    finally:
        g.close()
    if not save.is_file():
        parser.exit(1, 'Guest did not save the requested checkpoint\n')


if __name__ == '__main__':
    main()
