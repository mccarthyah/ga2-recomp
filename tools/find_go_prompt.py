#!/usr/bin/env python3
"""Find the arcade GO arrow in native RGB frames and log sightings in a replay."""
import argparse
import hashlib
from pathlib import Path

from play_ga2 import Guest, default_exe
from check_scene1_clear import roster_route
from probe_four_player import four_player_route
from stress_native_play import PLAYER_CLEAR_FRAMES, player_clear_route, player_magic_route, practice_clear_route, save_png

# Palette and sampled rows from a visually confirmed GO arrow inside the cave.
# Dots are transparent/background, not part of the match.
PALETTE = dict(zip('ABCDEF', map(bytes, ((255, 239, 148), (255, 255, 214),
    (231, 214, 82), (214, 181, 49), (181, 148, 0), (148, 115, 0)))))
ANCHOR = 'BCABCECECECECEAEF' + 'B' * 24  # row 48, starting at x=250 in reference
SAMPLES = (
    (-6, '................BCCC'),
    (-2, '.....A..........AE.......DDCCCCCCCCCCCCCCCAAAAAAAAAAAACCC'),
    (6, '................ACCCE'),
    (19, '........CDE........DDDCADD.....ADDD'),
    (23, '.........EDDDDDDE........DDDE.......BDDD'),
)
UP_SAMPLES = (
    (-11, '........................CCAED......BD.FDDDCF.....BDD'),
    (-6, '...............BAFF..DDBEE.........BDF.....DCC......ED'),
    (-1, '................FECAFEE....BDC..FCC...BADDDCCDC..........DE'),
    (13, '..............................BCDDCCCCEEDDDEF'),
    (14, '...............................BCCDDDDDCCAADE'),
    (15, '................................BACCCCC....AE'),
)
PATTERNS = (
    (ANCHOR, 2, SAMPLES, ('right', 'left')),
    ('BBAAAAACD', 38, UP_SAMPLES, ('up', 'up')),
)


def compile_patterns():
    for signature, origin, samples, labels in PATTERNS:
        points = tuple((x - origin, dy, PALETTE[c]) for dy, row in samples
                       for x, c in enumerate(row) if c != '.')
        for direction, label in zip((1, -1), labels):
            anchor = b''.join(PALETTE[c] for c in signature[::direction])
            yield anchor, len(signature), direction, label, points


COMPILED_PATTERNS = tuple(compile_patterns())


def find_go_prompts(width, pixels):
    """Yield an anchor position and movement direction for supported GO sprites."""
    for anchor, length, direction, label, points in COMPILED_PATTERNS:
        start = 0
        while (offset := pixels.find(anchor, start)) != -1:
            start = offset + 1
            if offset % 3:
                continue
            y, x = divmod(offset // 3, width)
            if x + length > width:
                continue
            if direction == -1:
                x += length - 1
            if all(0 <= x + dx * direction < width and 0 <= y + dy < 224
                   and pixels.startswith(color, 3 * ((y + dy) * width + x + dx * direction))
                   for dx, dy, color in points):
                yield x, y, label


class CaveSteering:
    """In the cave approach, switch off combat when the Up prompt appears."""
    def __init__(self, start=32000, stride=12, phase=8, follow_right=False):
        self.start = start
        self.stride = stride
        self.phase = phase
        self.trigger_frame = None
        self.follow_right = follow_right
        self.right_frame = None

    def samples(self, frame):
        return ((self.trigger_frame is None or (self.follow_right and self.right_frame is None))
                and frame >= self.start and frame % self.stride == self.phase)

    def observe(self, frame, width, pixels):
        if self.samples(frame):
            self.observe_matches(frame, find_go_prompts(width, pixels))

    def observe_matches(self, frame, matches):
        if not self.samples(frame):
            return
        if self.trigger_frame is None:
            if any(direction == 'up' for _, _, direction in matches):
                self.trigger_frame = frame
        elif any(direction == 'right' and y < 80 for _, y, direction in matches):
            # The entrance can show both arrows. The new cave arrow is high up.
            self.right_frame = frame

    def input(self, frame, original):
        if self.right_frame is not None and frame > self.right_frame:
            elapsed = frame - self.right_frame - 1
            return 6144 | 64 | (4 if elapsed >= 360 and elapsed % 180 < 8 else 0)
        if self.trigger_frame is None or frame <= self.trigger_frame:
            return original
        phase = (frame - self.trigger_frame - 1) % 600
        # Line up with the mouth, then hold Up; sweep left if still blocked.
        direction = 64 if phase < 75 else 32 if phase < 410 else 128 if phase < 470 else 32
        return 6144 | direction


AUTO_GO_FINAL_FRAME = 58680
AUTO_GO_RGB_SHA256 = '9217108e5cbf0f09265d6be691de4dc74bcd512c13347839b2011cccbbbdb04c'


def auto_cave_steering():
    return CaveSteering(start=57000, stride=6, phase=0)


def check_auto_go(guest, output):
    steering = auto_cave_steering()
    for i, mask in enumerate(practice_clear_route(AUTO_GO_FINAL_FRAME + 1)):
        draw = steering.samples(i) or i == AUTO_GO_FINAL_FRAME
        frame = guest.step(steering.input(i, mask) | (0 if draw else 1024))
        if frame:
            width, pixels = frame
            steering.observe(i, width, pixels)
    save_png(output / 'auto-go-final.png', f'P6\n{width} 224\n255\n'.encode() + pixels)
    if steering.trigger_frame is None or hashlib.sha256(pixels).hexdigest() != AUTO_GO_RGB_SHA256:
        raise RuntimeError('Automated GO cave checkpoint did not match')
    print(f'GO Up at frame {steering.trigger_frame}; cave checkpoint matched at {AUTO_GO_FINAL_FRAME}.')


SCENE2_GO_FRAMES = 40501


def scene2_route(total):
    yield from player_magic_route(min(total, PLAYER_CLEAR_FRAMES))
    for i in range(max(0, total - PLAYER_CLEAR_FRAMES)):
        yield 6144 | 64 | (4 if i % 180 < 8 else 0)


def scene2_sweep(frame, mask):
    if frame < SCENE2_GO_FRAMES:
        return mask
    elapsed = frame - SCENE2_GO_FRAMES
    phase = elapsed % 480
    move = 64 if phase < 300 else 96 if phase < 390 else 80
    action = 4 if elapsed % 240 < 8 else 1 if elapsed % 22 < 8 else 0
    return 6144 | move | action


def scene2_pull_probe(frame, mask):
    if frame < 49001:
        return scene2_sweep(frame, mask)
    elapsed = frame - 49001
    phase = elapsed % 360
    move = 128 if phase < 45 else 32 if phase < 130 else 64
    return 6144 | move | (1 if elapsed % 24 < 8 else 0) | (4 if elapsed % 240 < 8 else 0)


def chamber_input(frame, trigger):
    elapsed = frame - trigger - 1
    phase = elapsed % 720
    move = 64 if phase < 420 else 80 if phase < 550 else 96
    return 6144 | move | (4 if elapsed >= 180 and elapsed % 180 < 8 else 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--auto', action='store_true', help='verify the full scripted run without player-recorded inputs')
    parser.add_argument('--route', choices=('magic-first', 'player-clear', 'roster', 'four-player', 'scene2'), default='player-clear')
    parser.add_argument('--chamber-go', action='store_true', help='follow the next GO Right after reaching the lit chamber')
    parser.add_argument('--pull-probe', action='store_true', help='test movement and Attack around the dark cave Pull prompts')
    parser.add_argument('--cave-sweep', action='store_true', help='continue Scene 2 with diagonal sweeps past the cave passage')
    parser.add_argument('--follow-up', action='store_true', help='steer the solo player after a GO Up match')
    parser.add_argument('--slot', type=int, choices=range(4), default=0)
    parser.add_argument('--frames', type=int, help='override replay length')
    parser.add_argument('--start', type=int)
    parser.add_argument('--stride', type=int, default=12)
    parser.add_argument('--output', type=Path, default=Path('build/go-prompts'))
    args = parser.parse_args()
    default_frames = {'roster': (59501, 98001, 59661, 59661)[args.slot],
                      'four-player': 14001, 'scene2': SCENE2_GO_FRAMES}
    total = args.frames if args.frames is not None else default_frames.get(args.route, PLAYER_CLEAR_FRAMES)
    start = args.start if args.start is not None else (
        max(0, total - 4000) if args.route == 'roster' else
        2400 if args.route == 'four-player' else
        PLAYER_CLEAR_FRAMES - 1 if args.route == 'scene2' else 14179)
    if not 0 <= start < total <= 100000 or args.stride < 1:
        parser.error('Invalid scan start or stride')
    if args.chamber_go and not args.pull_probe:
        parser.error('--chamber-go requires --pull-probe')
    chamber_go_frame = None
    if (args.cave_sweep or args.pull_probe) and (args.route != 'scene2' or not args.follow_up or args.auto):
        parser.error('--cave-sweep and --pull-probe require --route scene2 --follow-up')
    if args.follow_up and (args.route == 'four-player' or args.auto):
        parser.error('--follow-up is for solo scan routes; --auto already steers')
    steering = (CaveSteering(start, args.stride, start % args.stride, follow_right=args.route == 'scene2')
                if args.follow_up else None)
    args.output.mkdir(parents=True, exist_ok=True)
    guest = Guest(args.eeprom.resolve(), args.exe.resolve())
    last_seen = {}
    sightings = 0
    i = 0
    last_sample = None
    try:
        if args.auto:
            check_auto_go(guest, args.output)
            return
        if args.route == 'four-player':
            def co_op():
                for i, pads in enumerate(four_player_route(total)):
                    if i >= 6501:
                        move = 64 | (4 if i % 180 < 8 else 0)
                        pads = (6144 | move, move, move, move)
                    yield pads
            route = co_op()
        elif args.route == 'roster':
            route = ((mask,) for mask in roster_route(total, args.slot))
        elif args.route == 'scene2':
            route = ((mask,) for mask in scene2_route(total))
        else:
            masks = player_magic_route if args.route == 'magic-first' else player_clear_route
            route = ((mask,) for mask in masks(total))
        for i, (mask, *others) in enumerate(route):
            draw = i >= start and ((i - start) % args.stride == 0 or i == total - 1)
            if steering is not None:
                mask = steering.input(i, mask)
            if args.pull_probe:
                mask = scene2_pull_probe(i, mask)
            elif args.cave_sweep:
                mask = scene2_sweep(i, mask)
            if chamber_go_frame is not None:
                mask = chamber_input(i, chamber_go_frame)
            frame = guest.step((mask | (0 if draw else 1024), *others))
            if frame is None:
                continue
            width, pixels = frame
            last_sample = (i, width, pixels)
            if i == total - 1:
                save_png(args.output / 'final-frame.png', f'P6\n{width} 224\n255\n'.encode() + pixels)
            matches = list(find_go_prompts(width, pixels))
            if steering is not None:
                before = steering.trigger_frame, steering.right_frame
                steering.observe_matches(i, matches)
                if before[0] != steering.trigger_frame:
                    print(f'Frame {i}: steering toward GO Up', flush=True)
                if before[1] != steering.right_frame:
                    print(f'Frame {i}: steering toward GO Right', flush=True)
            if (args.chamber_go and chamber_go_frame is None and i >= 53000
                    and any(d == 'right' and y < 80 for _, y, d in matches)):
                chamber_go_frame = i
                print(f'Frame {i}: steering toward chamber GO Right', flush=True)
            if not matches:
                continue
            directions = {direction for _, _, direction in matches}
            if any(i - last_seen.get(direction, -100000) > max(90, args.stride) for direction in directions):
                print(f'Frame {i}: GO {matches}', flush=True)
                save_png(args.output / f'go-{i}.png', f'P6\n{width} 224\n255\n'.encode() + pixels)
                sightings += 1
            last_seen.update(dict.fromkeys(directions, i))
    except RuntimeError as error:
        if last_sample is not None:
            frame_index, width, pixels = last_sample
            save_png(args.output / f'last-sampled-{frame_index}.png',
                     f'P6\n{width} 224\n255\n'.encode() + pixels)
        parser.exit(1, f'Frame {i}: {error}\n')
    finally:
        guest.close()
    if not sightings:
        parser.exit(1, 'No supported GO arrow matched in the sampled frames.\n')


if __name__ == '__main__':
    main()
