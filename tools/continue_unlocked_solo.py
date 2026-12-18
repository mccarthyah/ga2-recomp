#!/usr/bin/env python3
"""Explore a no-practice-lock solo route, recording all inputs and samples.

Coin/Start attempts and the state-based policy are heuristics, not evidence of a
successful continue, fixed identity, survival, control, progression, or a clear.
Independently replay each full stream from boot and inspect the captures.
"""
import argparse
import json
import os
from pathlib import Path

from autopilot import State
from play_ga2 import Guest, ROOT, default_exe
from probe_coop_progress import aim
from probe_scene2 import courtyard_boss_input
from stress_native_play import save_png


SELECTION = {'stern': (32, 0), 'trix': (32, 1), 'dora': (16, 1), 'goah': (16, 2)}
EXTRA = (0x7ee5d, 0x7c275, 0x8168f, 0x79426, 0x8a4e1, 0x8ddf4, 0x8de21)
# Earlier practice-lock gap experiments, reapplied experimentally to unlocked
# checkpoints; these inputs are not proof that the starting positions match.
RUNNING_JUMP = {
    'dora': ((4, 66), (51, 64), (6, 0), (2, 64), (2, 0), (8, 64), (6, 66), (141, 64)),
    'trix': ((4, 66), (70, 64), (6, 0), (2, 64), (2, 0), (8, 96), (6, 98),
             (65, 96), (6, 0), (2, 64), (2, 0), (8, 64), (6, 66), (140, 64)),
}


def scripted_mask(segments, elapsed):
    for duration, mask in segments:
        if elapsed < duration:
            return mask
        elapsed -= duration
    return None


def boot_input(hero, frame):
    """Coin, select a portrait and Start using absolute zero-based frames."""
    direction, count = SELECTION[hero]
    if frame < 8:
        return 512
    if any(155 + 42 * i <= frame < 162 + 42 * i for i in range(count)):
        return direction
    return 256 if 260 <= frame < 270 else 0


def continue_input(phase):
    """Coin/Start attempt with neutral directions; not a continue-state oracle."""
    if phase < 8:
        return 512
    if 24 <= phase < 32 or 145 <= phase < 153:
        return 256
    return 0


class LedgeJump:
    """One experimental lined-up jump; coordinates are scene-specific guesses."""
    def __init__(self, x, lane, direction=64):
        self.x, self.lane, self.direction = x, lane, direction
        self.start = None

    def input(self, frame, state):
        if state is None:
            return 0
        if self.start is not None:
            elapsed = frame - self.start
            if elapsed < 8:
                return self.direction | 2
            if elapsed < 93:
                return self.direction
            return None  # resume the ordinary combat policy
        if state.lane <= self.lane and abs(state.x - self.x) <= 12 and state.state in (0, 1, 10, 11):
            self.start = frame
            return self.direction | 2
        # Steer into the back lane while aligning with the launch point.
        return ((32 if state.lane > self.lane else 0) |
                (64 if state.x < self.x - 12 else 128 if state.x > self.x + 12 else 0))


class Policy:
    def __init__(self, hero, boot, mode, neutral_frames=300, cooldown=600, hold_candidate_states=False,
                 jump_x=160, jump_lane=208, jump_direction=64, running_lead=None,
                 targets=(), only_targets=False, aim_attack=1, aim_reach=24,
                 candidate_states=(26, 65), aim_max_x=None):
        self.hero, self.boot, self.mode = hero, boot, mode
        self.neutral_frames, self.cooldown = neutral_frames, cooldown
        self.hold_candidate_states = hold_candidate_states
        self.candidate_states = tuple(candidate_states)
        self.targets = tuple(targets)
        self.only_targets, self.aim_attack, self.aim_reach = only_targets, aim_attack, aim_reach
        self.aim_max_x = aim_max_x
        self.ledge_jump = LedgeJump(jump_x, jump_lane, jump_direction) if mode == 'ledge-jump' else None
        self.script_start = None
        self.running_jump = RUNNING_JUMP.get(hero)
        if self.running_jump is not None and running_lead is not None:
            segments = list(self.running_jump)
            segments[1] = (running_lead, segments[1][1])
            self.running_jump = tuple(segments)
        self.retry_start, self.last_retry, self.death_frames = None, -cooldown, 0
        self.retries = []

    def input(self, frame, state):
        if self.boot and frame < 850:
            return boot_input(self.hero, frame)
        # These are only candidate states; no claim that they mean death.
        self.death_frames = self.death_frames + 1 if state and state.state in self.candidate_states else 0
        if (self.retry_start is None and self.death_frames >= 20 and
                frame - self.last_retry >= self.cooldown):
            self.retry_start = frame
            self.last_retry = frame
            self.retries.append(frame + 1)
        if self.retry_start is not None:
            phase = frame - self.retry_start
            if phase < self.neutral_frames:
                return continue_input(phase)
            self.retry_start = None
        # Conservative experiment only: these states are not validated as
        # selection/death. Holding neutral can stall or miss a real continue.
        if self.hold_candidate_states and state and state.state in self.candidate_states:
            return 0
        if self.mode == 'mash-right':
            return 64 | (3 if frame % 2 == 0 else 0)
        if self.mode == 'mash':
            return 3 if frame % 2 == 0 else 0
        if self.mode == 'up':
            return 32 | (1 if frame % 24 < 7 else 0)
        if self.mode == 'down':
            return 16 | (1 if frame % 24 < 7 else 0)
        if self.mode == 'down-right':
            return 80 | (1 if frame % 24 < 7 else 0)
        if self.mode == 'right':
            return 64 | (1 if frame % 24 < 7 else 0)
        if self.mode == 'left':
            return 128 | (1 if frame % 24 < 7 else 0)
        if self.mode in ('jump-up-right', 'jump-up-left', 'jump-left', 'jump-down-left'):
            direction = {'jump-up-right': 96, 'jump-up-left': 160,
                         'jump-left': 128, 'jump-down-left': 144}[self.mode]
            return direction | (2 if frame % 80 < 8 else 0)
        if self.mode == 'courtyard-boss':
            return courtyard_boss_input(frame, state)
        if self.mode == 'running-jump':
            if self.script_start is None:
                if state is None or state.state not in (0, 1, 10, 11):
                    return 0
                self.script_start = frame
            mask = scripted_mask(self.running_jump, frame - self.script_start)
            if mask is not None:
                return mask
        if self.ledge_jump:
            mask = self.ledge_jump.input(frame, state)
            if mask is not None:
                return mask
        targets = self.targets if self.only_targets else EXTRA + self.targets
        return aim(state, 0, frame, live=True, native_lane=True, reach=self.aim_reach,
                   attack=self.aim_attack, use_magic=True, extra=targets, only=self.only_targets,
                   max_target_x=self.aim_max_x)


def checkpoint_input(policy, frame, state, first_loaded_frame):
    """Do not send direction before observing a loaded checkpoint's state."""
    return 0 if first_loaded_frame else policy.input(frame, state)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--hero', choices=tuple(SELECTION), required=True)
    p.add_argument('--load', type=Path, help='native v2 checkpoint; omit to boot')
    p.add_argument('--frames', type=int, required=True)
    p.add_argument('--output', type=Path, required=True, help='new output directory')
    p.add_argument('--mode', choices=('aim', 'up', 'down', 'down-right', 'right', 'left',
                                     'mash', 'mash-right', 'jump-up-right', 'jump-up-left', 'jump-left',
                                     'jump-down-left', 'ledge-jump', 'running-jump', 'courtyard-boss'), default='aim')
    p.add_argument('--jump-x', type=int, default=160, help='experimental ledge launch x in screen coordinates')
    p.add_argument('--jump-lane', type=int, default=208, help='maximum native lane depth for ledge launch')
    p.add_argument('--jump-direction', type=int, choices=(64, 80, 96), default=64,
                   help='direction during experimental jump: right 64, down-right 80, up-right 96')
    p.add_argument('--running-lead', type=int, help='override the first Right duration in a running-jump script')
    p.add_argument('--target', type=lambda value: int(value, 16), action='append', default=[],
                   help='additional hexadecimal combat target handler (repeatable)')
    p.add_argument('--only-targets', action='store_true', help='aim only at explicitly supplied handlers')
    p.add_argument('--aim-attack', type=int, choices=(1, 2, 3), default=1,
                   help='attack/jump action pulse for aim steering')
    p.add_argument('--aim-reach', type=int, default=24, help='target horizontal standoff distance')
    p.add_argument('--aim-max-x', type=int, help='experimental maximum screen x for combat targets')
    p.add_argument('--stride', type=int, default=600)
    p.add_argument('--neutral-frames', type=int, default=300,
                   help='neutral frames after each continue attempt (not a selection-state oracle)')
    p.add_argument('--cooldown', type=int, default=600, help='minimum frames between continue attempts')
    p.add_argument('--hold-candidate-states', action='store_true',
                   help='hold neutral outside retries while in the configured candidate states; may stall')
    p.add_argument('--candidate-states', choices=('26,65', '26'), default='26,65',
                   help='experimental retry/hold states; omitting 65 can send input during selection')
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    args = p.parse_args()
    if args.frames < 1 or args.stride < 1:
        p.error('frames and stride must be positive')
    if args.mode == 'running-jump' and args.hero not in RUNNING_JUMP:
        p.error('running-jump has only Trix and Dora experimental scripts')
    if args.running_lead is not None and (args.mode != 'running-jump' or not 1 <= args.running_lead <= 200):
        p.error('running-lead requires running-jump and must be between 1 and 200')
    if args.only_targets and not args.target:
        p.error('only-targets requires at least one target')
    if args.aim_reach < 0 or any(target < 0 for target in args.target):
        p.error('target handlers and aim reach must be nonnegative')
    if args.neutral_frames < 153 or args.cooldown < args.neutral_frames:
        p.error('neutral frames must be at least 153 and cooldown at least the neutral interval')
    start = 0
    if args.load:
        header = args.load.read_bytes()[:21]
        if len(header) != 21 or header[:17] != b'GA2-WORLD-STATE-2':
            p.error('load must be a native v2 checkpoint')
        start = int.from_bytes(header[17:21], 'little')
    args.output.mkdir(parents=True, exist_ok=False)
    output = args.output.resolve()
    env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
    env.update(GA2_STATE_STREAM='1', GA2_STATE_ALL_OBJECTS='1',
               GA2_SAVE_STATE=str(output / 'end.state'), GA2_SAVE_AFTER=str(start + args.frames))
    if args.load:
        env['GA2_LOAD_STATE'] = str(args.load.resolve())
    guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
    policy = Policy(args.hero, not args.load, args.mode, args.neutral_frames, args.cooldown,
                    args.hold_candidate_states, args.jump_x, args.jump_lane, args.jump_direction,
                    args.running_lead, args.target, args.only_targets, args.aim_attack, args.aim_reach,
                    tuple(map(int, args.candidate_states.split(','))), args.aim_max_x)
    state, inputs, samples = None, [], []
    try:
        for i in range(args.frames):
            frame = start + i
            # A loaded checkpoint may already be in character selection. The
            # previous frame's state is unknown until one frame has been read.
            mask = checkpoint_input(policy, frame, state, bool(args.load and i == 0))
            draw = i % args.stride == args.stride - 1 or i == args.frames - 1
            if not draw:
                mask |= 1024
            inputs.append(mask)
            picture = guest.step(mask)
            state = State(guest.state_line)
            if picture:
                width, rgb = picture
                save_png(output / f'{frame + 1:06}.png', f'P6\n{width} 224\n255\n'.encode() + rgb)
                samples.append({'frame': frame + 1, 'x': state.x, 'lane': state.lane,
                                'state': state.state, 'scroll': state.scroll})
    finally:
        guest.close()
        (output / 'inputs.txt').write_text(''.join(f'{mask}\n' for mask in inputs))
        (output / 'summary.json').write_text(json.dumps({
            'hero_intended': args.hero, 'start_frame': start, 'frames_attempted': len(inputs),
            'mode': args.mode, 'neutral_frames': args.neutral_frames, 'cooldown': args.cooldown,
            'hold_candidate_states': args.hold_candidate_states,
            'candidate_states': list(policy.candidate_states),
            'running_jump_start_frame': policy.script_start + 1 if policy.script_start is not None else None,
            'running_lead': args.running_lead,
            'combat_targets': [hex(target) for target in args.target],
            'only_targets': args.only_targets, 'aim_attack': args.aim_attack, 'aim_reach': args.aim_reach,
            'aim_max_x': args.aim_max_x,
            'ledge_jump': ({'target_x': args.jump_x, 'max_lane': args.jump_lane,
                            'direction': args.jump_direction,
                            'start_frame': policy.ledge_jump.start + 1 if policy.ledge_jump.start is not None else None}
                           if policy.ledge_jump else None),
            'continue_attempt_frames': policy.retries, 'samples': samples,
            'qualification': 'Heuristic exploration; no identity, life, control, or ending assertion.'
        }, indent=2) + '\n')
    if not (output / 'end.state').is_file():
        raise RuntimeError('checkpoint not saved; preserve partial inputs and inspect failure')
    print(f'Attempted {len(inputs)} frames from {start}; inspect evidence and independently replay from boot.')


if __name__ == '__main__':
    main()
