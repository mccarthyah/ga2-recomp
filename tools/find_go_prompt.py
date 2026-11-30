#!/usr/bin/env python3
"""Find the arcade GO arrow in native RGB frames and log sightings in a replay."""
import argparse
from pathlib import Path

from play_ga2 import Guest, default_exe
from stress_native_play import PLAYER_CLEAR_FRAMES, player_clear_route, player_magic_route, save_png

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


def find_go_prompts(width, pixels):
    """Yield an anchor position and movement direction for supported GO sprites."""
    for signature, origin, samples, labels in PATTERNS:
        points = tuple((x - origin, dy, PALETTE[c]) for dy, row in samples
                       for x, c in enumerate(row) if c != '.')
        for direction, label in zip((1, -1), labels):
            anchor = b''.join(PALETTE[c] for c in signature[::direction])
            start = 0
            while (offset := pixels.find(anchor, start)) != -1:
                start = offset + 1
                if offset % 3:
                    continue
                y, x = divmod(offset // 3, width)
                if x + len(signature) > width:
                    continue
                if direction == -1:
                    x += len(signature) - 1
                if all(0 <= x + dx * direction < width and 0 <= y + dy < 224
                       and pixels.startswith(color, 3 * ((y + dy) * width + x + dx * direction))
                       for dx, dy, color in points):
                    yield x, y, label


class CaveSteering:
    """In the cave approach, switch off combat when the Up prompt appears."""
    trigger_frame = None

    def observe(self, frame, width, pixels):
        if self.trigger_frame is None and frame >= 32000 and frame % 12 == 8:
            if any(direction == 'up' for _, _, direction in find_go_prompts(width, pixels)):
                self.trigger_frame = frame

    def input(self, frame, original):
        if self.trigger_frame is None or frame <= self.trigger_frame:
            return original
        phase = (frame - self.trigger_frame - 1) % 600
        # Line up with the mouth, then hold Up; sweep left if still blocked.
        direction = 64 if phase < 75 else 32 if phase < 410 else 128 if phase < 470 else 32
        return 6144 | direction


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--route', choices=('magic-first', 'player-clear'), default='player-clear')
    parser.add_argument('--start', type=int, default=14179)
    parser.add_argument('--stride', type=int, default=12)
    parser.add_argument('--output', type=Path, default=Path('build/go-prompts'))
    args = parser.parse_args()
    if not 0 <= args.start < PLAYER_CLEAR_FRAMES or args.stride < 1:
        parser.error('Invalid scan start or stride')
    args.output.mkdir(parents=True, exist_ok=True)
    guest = Guest(args.eeprom.resolve(), args.exe.resolve())
    last_seen = {}
    sightings = 0
    try:
        route = player_magic_route if args.route == 'magic-first' else player_clear_route
        for i, mask in enumerate(route(PLAYER_CLEAR_FRAMES)):
            draw = i >= args.start and ((i - args.start) % args.stride == 0 or i == PLAYER_CLEAR_FRAMES - 1)
            frame = guest.step(mask | (0 if draw else 1024))
            if frame is None:
                continue
            width, pixels = frame
            matches = list(find_go_prompts(width, pixels))
            if not matches:
                continue
            directions = {direction for _, _, direction in matches}
            if any(i - last_seen.get(direction, -100000) > max(90, args.stride) for direction in directions):
                print(f'Frame {i}: GO {matches}', flush=True)
                save_png(args.output / f'go-{i}.png', f'P6\n{width} 224\n255\n'.encode() + pixels)
                sightings += 1
            last_seen.update(dict.fromkeys(directions, i))
    finally:
        guest.close()
    if not sightings:
        parser.exit(1, 'No supported GO arrow matched in the sampled frames.\n')


if __name__ == '__main__':
    main()
