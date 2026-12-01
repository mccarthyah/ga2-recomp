#!/usr/bin/env python3
"""Verify a native Scene 2 checkpoint and probe short state-driven continuations."""
import argparse
import hashlib
import os
from pathlib import Path
import time

from autopilot import State
from find_go_prompt import (CaveSteering, PLAYER_CLEAR_FRAMES, chamber_input, find_go_prompts,
                            scene2_pull_probe, scene2_route)
from play_ga2 import Guest, default_exe
from stress_native_play import save_png

CHECKPOINT = 65001  # frame count, not zero-based index
STRIDE = 24
LOCKS = 6144


def guest(args, **env):
    return Guest(args.eeprom.resolve(), args.exe.resolve(),
                 environment=dict(os.environ, GA2_STATE_STREAM='1', **env), state_stream=True)


def capture(args, path):
    start = PLAYER_CLEAR_FRAMES - 1
    steering = CaveSteering(start, STRIDE, start % STRIDE, follow_right=True)
    trigger = None
    full = guest(args, GA2_SAVE_STATE=str(path), GA2_SAVE_AFTER=str(CHECKPOINT))
    resumed = None
    try:
        for i, mask in enumerate(scene2_route(CHECKPOINT)):
            draw = i >= start and (i - start) % STRIDE == 0
            mask = scene2_pull_probe(i, steering.input(i, mask))
            if trigger is not None:
                mask = chamber_input(i, trigger)
            frame = full.step(mask | (0 if draw else 1024))
            if frame is not None:
                matches = list(find_go_prompts(*frame))
                steering.observe_matches(i, matches)
                if trigger is None and i >= 53000 and any(d == 'right' and y < 80 for _, y, d in matches):
                    trigger = i
        if trigger != 53374:
            raise RuntimeError(f'Unexpected chamber GO frame: {trigger}')
        resumed = guest(args, GA2_LOAD_STATE=str(path))
        for i in range(CHECKPOINT, CHECKPOINT + 240):
            mask = chamber_input(i, trigger) | (1024 if i % 12 else 0)
            expected = full.step(mask)
            actual = resumed.step(mask)
            if expected != actual or full.state_line != resumed.state_line:
                raise RuntimeError(f'Restored state diverged at frame {i}')
        print('Checkpoint verified: 240 state lines and 20 RGB frames matched.', flush=True)
    finally:
        full.close()
        if resumed is not None:
            resumed.close()


def probe(args, path, lane_offset):
    native = guest(args, GA2_LOAD_STATE=str(path))
    best_x = None
    last_scroll = None
    blocked = 0
    cast = 0
    target_lane = None
    saw_go = False
    last_frame = None
    start = time.monotonic()
    try:
        for i in range(args.frames):
            draw = i % 24 == 0 or i == args.frames - 1
            mask = 64
            if target_lane is not None:
                lane = state.lane
                mask |= 16 if lane < target_lane - 4 else 32 if lane > target_lane + 4 else 0
            if blocked >= 120 and not saw_go and (blocked - 120) % 180 < 8:
                mask |= 4
                cast += (blocked - 120) % 180 == 0
            frame = native.step(LOCKS | mask | (0 if draw else 1024))
            state = State(native.state_line)
            x = state.x if state.x < 32768 else state.x - 65536
            progress = x, state.scroll
            if last_scroll != state.scroll or best_x is None or x >= best_x + 4:
                best_x, last_scroll, blocked = x, state.scroll, 0
            else:
                blocked += 1
            if target_lane is None:
                initial = progress, state.lane
                target_lane = max(0, state.lane + lane_offset)
            if frame:
                last_frame = frame
                saw_go = any(d == 'right' for _, _, d in find_go_prompts(*frame))
                if saw_go:
                    target_lane = state.lane
        print(f'lane {lane_offset:+}: {initial} -> {(progress, state.lane)}, '
              f'{cast} magic attempts, {len(state.visible())} nearby enemy candidates,  {time.monotonic() - start:.1f}s')
    except RuntimeError as error:
        print(f'lane {lane_offset:+}: stopped at frame {CHECKPOINT + i}: {error}')
    finally:
        native.close()
        if last_frame:
            width, pixels = last_frame
            save_png(args.output / f'lane-{lane_offset:+}.png', f'P6\n{width} 224\n255\n'.encode() + pixels)



def pull_matrix(args, path):
    """Compare button pulses against movement-only controls from identical state."""
    from concurrent.futures import ThreadPoolExecutor

    def run(case):
        move, action = case
        native = guest(args, GA2_LOAD_STATE=str(path))
        initial_scroll = peak_scroll = None
        try:
            for i in range(args.frames):
                mask = LOCKS | (move if i % 120 < 75 else 0) | (action if i % 18 < 7 else 0)
                frame = native.step(mask | (1024 if i != args.frames - 1 else 0))
                state = State(native.state_line)
                if initial_scroll is None:
                    initial_scroll = peak_scroll = state.scroll
                peak_scroll = max(peak_scroll, state.scroll)
            width, pixels = frame
            if peak_scroll != initial_scroll:
                save_png(args.output / f'pull-{move}-{action}.png', f'P6\n{width} 224\n255\n'.encode() + pixels)
            directions = sorted({d for _, _, d in find_go_prompts(width, pixels)})
            return (f'move={move:3} action={action}: scroll {initial_scroll} -> {state.scroll}'
                    f' (peak {peak_scroll}); final GO: {", ".join(directions) or "none"}')
        except RuntimeError as error:
            return f'move={move:3} action={action}: stopped at frame {CHECKPOINT + i}: {error}'
        finally:
            native.close()

    with ThreadPoolExecutor(max_workers=6) as executor:
        for result in executor.map(run, ((m, a) for m in (0, 16, 32, 128, 64, 96, 80) for a in range(4))):
            print(result, flush=True)


def follow_dark_go(args, path):
    native = guest(args, GA2_LOAD_STATE=str(path))
    trigger = None
    last = None
    peak = 0
    previous_scroll = None
    try:
        for i in range(args.frames):
            if trigger is None:
                mask = (80 if i % 120 < 75 else 0) | (3 if i % 18 < 7 else 0)
            else:
                elapsed = i - trigger
                if args.dark_combat:
                    phase = elapsed - 1
                    mask = (80 if phase % 120 < 75 else 64) | (1 if phase % 18 < 7 else 0)
                else:
                    mask = 64 | (4 if elapsed > 180 and elapsed % 180 < 8 else 0)
            draw = i % 12 == 0 or i == args.frames - 1
            frame = native.step(LOCKS | mask | (0 if draw else 1024))
            state = State(native.state_line)
            peak = max(peak, state.scroll)
            if previous_scroll is not None and state.scroll < previous_scroll - 256:
                print(f'Frame {CHECKPOINT + i}: scroll wrapped {previous_scroll} -> {state.scroll}', flush=True)
            previous_scroll = state.scroll
            if frame:
                last = frame
                if trigger is None and state.scroll >= 300 and any(d == 'right' for _, _, d in find_go_prompts(*frame)):
                    trigger = i
                    print(f'Frame {CHECKPOINT + i}: following dark passage GO Right at scroll {state.scroll}', flush=True)
        if trigger is None:
            raise RuntimeError('Dark passage GO Right was not detected')
    finally:
        native.close()
        print(f'Peak scroll: {peak}', flush=True)
        if last:
            width, pixels = last
            save_png(args.output / 'dark-go-final.png', f'P6\n{width} 224\n255\n'.encode() + pixels)


def courtyard_boss_input(frame, state, armored_pair=False):
    """Line up with the armored boss and close into jumping-attack range."""
    handler = 0x85830 if armored_pair else 0x8424c
    candidates = [v for v in state.objs.values() if v[0] == handler and v[-1] != 22] if state else []
    boss = min(candidates, key=lambda v: abs(v[1] - state.x) + abs(v[3] - state.lane), default=None)
    move = 96
    if boss:
        dx, lane_delta = boss[1] - state.x, boss[3] - state.lane
        move = (32 if lane_delta < -5 else 16 if lane_delta > 5 else 0)
        if abs(dx) > 20 or (frame % 24 < 3 and abs(dx) > 5):
            move |= 64 if dx > 0 else 128
    return move | (3 if frame % 24 < 8 else 0)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--output', type=Path, default=Path('build/scene2-probe'))
    parser.add_argument('--frames', type=int, default=1800)
    parser.add_argument('--dark-combat', action='store_true', help='use diagonal movement and Attack after dark GO Right')
    modes = parser.add_mutually_exclusive_group()
    combat = parser.add_mutually_exclusive_group()
    combat.add_argument('--cavern-right-attack', action='store_true', help='walk right with Attack pulses')
    combat.add_argument('--cavern-right-magic', action='store_true', help='walk right with Magic pulses')
    combat.add_argument('--cavern-right-jump', action='store_true', help='walk right with Jump pulses')
    combat.add_argument('--cavern-gap', action='store_true', help='cross the broken bridge with Down + Right and Attack + Jump')
    combat.add_argument('--cavern-bridge', action='store_true', help='advance from the chest with Up + Right and Magic pulses')
    combat.add_argument('--cavern-hold', action='store_true', help='pulse Attack + Jump without steering')
    combat.add_argument('--cavern-rally', action='store_true', help='fight in place first, then advance once the camera moves')
    parser.add_argument('--armored-pair-flank', action='store_true', help='move Down and pulse Attack to flank the armored pair')
    parser.add_argument('--armored-pair', action='store_true', help='target the two armored enemies after the courtyard')
    parser.add_argument('--courtyard-boss', action='store_true', help='use position-guided jumping attacks against the armored courtyard boss')
    parser.add_argument('--village-exit', action='store_true', help='alternate rightward and stationary jumping attacks at the settlement exit')
    parser.add_argument('--village-wall-cross', action='store_true', help='jump right from the wall checkpoint')
    parser.add_argument('--village-wall', action='store_true', help='jump onto the village wall, then fight while moving to the lower lane')
    parser.add_argument('--tavern-hold', action='store_true', help='pulse Attack without steering in the tavern')
    parser.add_argument('--village-hold', action='store_true', help='fight in place with Attack + Jump at the burning village')
    parser.add_argument('--mushroom-jump', action='store_true', help='fight with jumping attacks, then jump right across the mushrooms')
    modes.add_argument('--village', type=Path, metavar='STATE', help='continue the Right branch from the village entry checkpoint')
    modes.add_argument('--stalagmites', type=Path, metavar='STATE', help='probe Right and Attack + Jump from the post-boulder checkpoint')
    modes.add_argument('--boulder-up', action='store_true', help='probe Up from a native boulder checkpoint')
    parser.add_argument('--boulder-state', type=Path, default=Path('build/scene2-boulder.state'))
    modes.add_argument('--dark-go', action='store_true', help='follow GO Right after the successful dark cave input probe')
    modes.add_argument('--pull-matrix', action='store_true', help='compare 28 direction and action variants')
    parser.add_argument('--reuse', action='store_true', help='reuse a previously verified local checkpoint')
    args = parser.parse_args()
    if args.dark_combat and not args.dark_go:
        parser.error('--dark-combat requires --dark-go')
    if (args.cavern_rally or args.cavern_hold or args.cavern_bridge or args.cavern_gap or args.cavern_right_magic or args.cavern_right_jump or args.cavern_right_attack) and not args.stalagmites:
        parser.error('cavern combat modes require --stalagmites')
    if (args.mushroom_jump or args.village_hold or args.village_wall or args.village_wall_cross or args.village_exit or args.courtyard_boss or args.armored_pair or args.armored_pair_flank or args.tavern_hold) and not args.village:
        parser.error('village movement modes require --village')
    if args.frames < 1:
        parser.error('--frames must be positive')
    args.output.mkdir(parents=True, exist_ok=True)
    if args.boulder_up or args.stalagmites or args.village:
        checkpoint_path = args.village or args.stalagmites or args.boulder_state
        name = 'village' if args.village else 'stalagmites' if args.stalagmites else 'boulder-up'
        native = guest(args, GA2_LOAD_STATE=str(checkpoint_path.resolve()))
        try:
            initial_scroll = None
            state = None
            advance = not (args.cavern_rally or args.cavern_hold or args.mushroom_jump or args.village_hold)
            for i in range(args.frames):
                draw = i % 300 == 0 or i == args.frames - 1
                mask = ((64 if advance else 0) | (3 if i % 18 < 7 else 0)) if (args.stalagmites or args.village) else 32
                if args.tavern_hold:
                    mask = 1 if i % 18 < 7 else 0
                if args.armored_pair_flank:
                    mask = 16 | (1 if i % 18 < 7 else 0)
                if args.courtyard_boss or args.armored_pair:
                    mask = courtyard_boss_input(i, state, args.armored_pair)
                if args.village_exit:
                    mask = (64 if i % 480 < 160 else 0) | (3 if i % 18 < 7 else 0)
                if args.village_wall_cross:
                    mask = 64 | (2 if i % 18 < 7 else 0)
                if args.village_wall:
                    phase = i % 126
                    if i < 240:
                        mask = 96 | (2 if phase % 42 < 8 else 0)
                    else:
                        mask = (3 if phase % 42 < 8 else 0)
                        if phase < 63:
                            mask |= 64 | (32 if state.lane > 273 else 16 if state.lane < 267 else 0)
                if args.mushroom_jump:
                    mask = (64 if advance else 0) | ((2 if advance else 3) if i % 18 < 7 else 0)
                if args.cavern_bridge:
                    mask = 96 | (4 if i % 18 < 7 else 0)
                elif args.cavern_gap:
                    mask = 80 | (3 if i % 18 < 7 else 0)
                elif args.cavern_right_magic or args.cavern_right_jump or args.cavern_right_attack:
                    action = 4 if args.cavern_right_magic else 2 if args.cavern_right_jump else 1
                    mask = 64 | (action if i % 18 < 7 else 0)
                frame = native.step(LOCKS | mask | (0 if draw else 1024))
                if frame or args.cavern_rally or args.mushroom_jump or args.village_wall or args.courtyard_boss or args.armored_pair:
                    state = State(native.state_line)
                    if initial_scroll is None:
                        initial_scroll = state.scroll
                    if not advance and ((args.cavern_rally and state.scroll >= initial_scroll + 112)
                                        or (args.mushroom_jump and state.scroll >= initial_scroll + 104)):
                        advance = True
                        print(f'{name} +{i}: camera advanced to {state.scroll}; moving right', flush=True)
                if frame:
                    width, pixels = frame
                    save_png(args.output / f'{name}-{i}.png', f'P6\n{width} 224\n255\n'.encode() + pixels)
                    directions = sorted({d for _, _, d in find_go_prompts(width, pixels)})
                    if directions:
                        print(f'{name} +{i}: GO {", ".join(directions)}', flush=True)
            print(f'{name}: x={state.x}, lane={state.lane}, scroll={initial_scroll} -> {state.scroll}')
        finally:
            native.close()
        return
    path = (args.output / 'scene2.state').resolve()
    if not args.reuse:
        marker = path.with_suffix('.sha256')
        marker.unlink(missing_ok=True)
        capture(args, path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        marker.write_text(digest + '\n')
        print('Checkpoint SHA256:', digest, flush=True)
    elif (not path.is_file() or not path.with_suffix('.sha256').is_file()
          or path.with_suffix('.sha256').read_text().strip() != hashlib.sha256(path.read_bytes()).hexdigest()):
        parser.error('No verified checkpoint in --output; run without --reuse first')
    if args.dark_go:
        follow_dark_go(args, path)
    elif args.pull_matrix:
        pull_matrix(args, path)
    else:
        for offset in (0, -16, 16):
            probe(args, path, offset)


if __name__ == '__main__':
    main()
