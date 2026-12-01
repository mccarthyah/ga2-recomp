#!/usr/bin/env python3
"""Save solo roster checkpoints and test Stern's forward combat input on each."""
import argparse
from functools import partial
from pathlib import Path

from check_scene1_clear import roster_route
from find_go_prompt import find_go_prompts
from probe_scene2 import State, guest
from stress_native_play import default_exe, save_png


ROSTER = {'trix': (1, 98001), 'dora': (2, 59661), 'goah': (3, 59661)}


def run(args, masks, checkpoint, frame_offset=0, load=None, sample=False, steer=None):
    env = {'GA2_SAVE_STATE': str(checkpoint.resolve()), 'GA2_SAVE_AFTER': str(frame_offset + len(masks))}
    if load is not None:
        env['GA2_LOAD_STATE'] = str(load.resolve())
    checkpoint.unlink(missing_ok=True)
    native = guest(args, **env)
    state = None
    try:
        for i, mask in enumerate(masks):
            last = i == len(masks) - 1
            draw = last or (sample and i % 300 == 0)
            if steer is not None:
                mask = steer(i, state)
            result = native.step(mask | (0 if draw else 1024))
            if steer is not None or last:
                state = State(native.state_line)
            if result is not None:
                width, rgb = result
                if sample:
                    for _, _, direction in find_go_prompts(width, rgb):
                        print(f'{args.character} +{i}: GO {direction}', flush=True)
                if last:
                    save_png(checkpoint.with_suffix('.png'), f'P6\n{width} 224\n255\n'.encode() + rgb)
                    print(f'{args.character} {checkpoint.stem}: x={state.x}, lane={state.lane}, scroll={state.scroll}', flush=True)
    finally:
        native.close()
    if not checkpoint.is_file():
        raise RuntimeError(f'Native run did not write {checkpoint}')



def follow_up_masks(character, frames):
    """Resume the forward checkpoint with the best tested input for each fighter."""
    for i in range(frames):
        if character == 'goah':
            if i < 7500:
                action = (3 if i < 478 else 64 | 2) if i % 18 < 7 else (64 if i >= 478 else 0)
            else:
                action = 3 if (i - 7500) % 18 < 7 else 0
        elif i < 4500:
            action = 3 if i % 18 < 7 else 0
        else:
            j = i - 4500
            phase = j % 600
            if character == 'dora':
                action = (128 if phase < 100 else 64 if phase > 400 else 0) | (3 if j % 30 < 8 else 0)
            else:
                action = (128 if phase < 35 else 0) | (4 if j % 30 < 8 else 0)
        yield 6144 | action


def trix_gate_input(frame, state):
    """Finish the surviving foe at the cave fork, then head right."""
    target = state.objs.get(14) if state else None
    move = 96
    if target and target[0] == 0x72880 and target[-1] != 22:
        dx, dl = target[1] - state.x, target[3] - state.lane
        move = 32 if dl < -5 else 16 if dl > 5 else 0
        if abs(dx) > 28 or (frame % 24 < 3 and abs(dx) > 5):
            move |= 64 if dx > 0 else 128
    return 6144 | move | (3 if frame % 24 < 8 else 0)


def target_input(frame, state, *, handlers, action, reach):
    """Align to the nearest live actor from the selected encounter."""
    targets = (v for v in state.objs.values()
               if v[0] in handlers and v[-1] != 22 and -24 <= v[1] <= 336) if state else ()
    target = min(targets, key=lambda v: abs(v[1] - state.x) + abs(v[3] - state.lane), default=None)
    move = 64
    if target is not None:
        dx, dl = target[1] - state.x, target[3] - state.lane
        move = 32 if dl < -6 else 16 if dl > 6 else 0
        if abs(dx) > reach or (frame % 30 < 4 and abs(dx) > 5):
            move |= 64 if dx > 0 else 128
    return 6144 | move | (action if frame % 30 < 8 else 0)


def dora_settlement(args, start):
    offset = 123481  # Verified checkpoint after the forest crossing and 7200-frame hold.
    stages = (
        ('dora-riders', 3600, (0x7c275, 0x79426), 1, 38),
        ('dora-shield', 6000, (0x7c275, 0x79426, 0x72880, 0x8424c, 0x7660e), 4, 42),
        ('dora-shared-field', 5000, (), 3, 0),
    )
    for name, frames, handlers, action, reach in stages:
        output = args.output / f'{name}.state'
        steer = partial(target_input, handlers=handlers, action=action, reach=reach) if handlers else None
        masks = [6144 | 64 | (3 if i % 18 < 7 else 0) for i in range(frames)]
        run(args, masks, output, offset, start, sample=True, steer=steer)
        offset += frames
        start = output


# Each experiment starts at a verified native replay boundary, not at an arbitrary save.
DORA_FIELD_PROBES = {
    'approach': (147081, (0x72880, 0x74454, 0x7660e), 3, 12),
    'dispatch': (150681, (0x72880, 0x7660e), 1, 38),
    'captain': (159081, (0x86fe6,), 3, 12),
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('character', choices=ROSTER)
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--output', type=Path, default=Path('build/roster-progress'))
    parser.add_argument('--reuse', action='store_true', help='reuse a compatible opening checkpoint from this probe')
    parser.add_argument('--follow-up', action='store_true', help='continue the existing 8,500-frame forward checkpoint')
    parser.add_argument('--dora-field', nargs=2, metavar=('PROBE', 'STATE'),
                        help='replay Dora’s approach, dispatch, or captain probe')
    parser.add_argument('--dora-settlement', type=Path, metavar='STATE',
                        help='replay Dora’s settlement exit from the frame-123481 checkpoint')
    parser.add_argument('--trix-gate', action='store_true', help='target the surviving fork enemy from Trix’s follow-up checkpoint')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    slot, opening_frames = ROSTER[args.character]
    if args.dora_field:
        name, filename = args.dora_field
        path = Path(filename)
        if args.character != 'dora' or name not in DORA_FIELD_PROBES or not path.is_file():
            parser.error('--dora-field requires dora, a known probe, and a valid input checkpoint')
        offset, handlers, action, reach = DORA_FIELD_PROBES[name]
        steer = partial(target_input, handlers=handlers, action=action, reach=reach)
        run(args, [0] * 3600, args.output / f'dora-field-{name}.state', offset, path,
            sample=True, steer=steer)
        return
    if args.dora_settlement:
        if args.character != 'dora' or not args.dora_settlement.is_file():
            parser.error('--dora-settlement requires dora and a valid input checkpoint')
        dora_settlement(args, args.dora_settlement)
        return
    if args.trix_gate:
        if args.character != 'trix':
            parser.error('--trix-gate requires trix')
        load = args.output / 'trix-follow-up.state'
        if not load.is_file():
            parser.error(f'missing checkpoint: {load}')
        run(args, [0] * 7500, args.output / 'trix-gate.state', opening_frames + 17800,
            load, sample=True, steer=trix_gate_input)
        return
    if args.follow_up:
        forward = args.output / f'{args.character}-forward.state'
        if not forward.is_file():
            parser.error(f'missing checkpoint: {forward}')
        frames = 12300 if args.character == 'goah' else 9300
        run(args, list(follow_up_masks(args.character, frames)),
            args.output / f'{args.character}-follow-up.state', opening_frames + 8500, forward, sample=True)
        return
    opening = args.output / f'{args.character}-scene2.state'
    if not args.reuse:
        run(args, roster_route(opening_frames, slot), opening)
    elif not opening.is_file():
        parser.error(f'missing checkpoint: {opening}')
    masks = [6144 | 64 | (3 if i % 18 < 7 else 0) for i in range(8500)]
    run(args, masks, args.output / f'{args.character}-forward.state', opening_frames, opening, sample=True)


if __name__ == '__main__':
    main()
