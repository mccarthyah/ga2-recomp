#!/usr/bin/env python3
"""Explore Stern's Scene 1 with reproducible controller input and capture stops."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import random
import re
import re
import struct
import subprocess
import zlib

from play_ga2 import PPM_HEADERS, PPM_HEADER_SIZE, ROOT, default_exe


def scenario(seed, frames):
    rng = random.Random(seed)
    # Fixed opening selects Stern, then lets the scripted introduction finish.
    masks = [256 if 100 <= i < 110 else 0 for i in range(min(850, frames))]
    while len(masks) < frames:
        move = rng.choice((64, 64, 64, 80, 96, 16, 32, 128, 144, 160, 0))
        action = rng.choice((0, 0, 1, 1, 2, 4))
        span = min(rng.randint(8, 95), frames - len(masks))
        masks.extend(move | (action if i % 18 < 8 else 0) for i in range(span))
    return masks


def forward_combat(frames):
    """Advance as Stern and pulse Attack rather than holding it down."""
    return [256 if 100 <= i < 110 else (64 | (1 if i % 22 < 8 else 0))
            if i >= 850 else 0 for i in range(frames)]


PLAYER_OPENING_FRAMES = 14179
PLAYER_CLEAR_FRAMES = PLAYER_OPENING_FRAMES + 59501 - 39001


def player_clear_route(frames):
    """Replay the recorded opening, then the proven overlook-to-cave inputs."""
    path = Path(__file__).with_name('replays') / 'stern-into-screen.json'
    runs = json.loads(path.read_text(encoding='utf-8'))
    opening = [mask for mask, count in runs for _ in range(count)]
    if len(opening) != PLAYER_OPENING_FRAMES:
        raise ValueError('Unexpected player opening replay length')
    yield from opening[:frames]
    if frames > PLAYER_OPENING_FRAMES:
        yield from list(practice_clear_route(39001 + frames - PLAYER_OPENING_FRAMES))[39001:]


def player_magic_route(frames):
    """Keep the player's opening, then favor movement and magic over melee."""
    for i, mask in enumerate(player_clear_route(frames)):
        j = i - PLAYER_OPENING_FRAMES
        # Preserve action inputs through the captive/pull sequence.
        yield mask & ~1 if j >= 0 and not 7000 <= j < 11000 else mask


def practice_clear_route(frames, *, forward_jumps=False):
    """Experimental Stern route; both practice locks are recorded in every frame."""
    for i in range(frames):
        if i < 850:
            mask = 256 if 100 <= i < 110 else 0
        elif i < 8000:
            lane = 16 if i % 360 < 16 else 32 if 180 < i % 360 < 196 else 0
            mask = 64 | lane | ((1, 4, 2)[i // 110 % 3] if i % 22 < 8 else 0)
        elif i <= 11000:
            mask = (32 if i < 8045 else 64) | (1 if i % 22 < 8 else 0)
        elif i <= 17000:
            mask = (128 if i < 11018 else 64 if i > 12200 else 0)
            mask |= 4 if i % 240 < 10 else 1 if i % 22 < 8 else 0
        elif i <= 24000:
            j = i - 17001
            move = 32 if j < 65 else 64 if j % 500 < 370 else 128
            action = 4 if j % 480 < 8 else 2 if j % 54 < 8 else 1 if j % 18 < 8 else 0
            mask = move | action
        elif i <= 26500:
            # Skirt the statue, then move up toward the cart encounter.
            if 25100 <= i < 25240:
                mask = 32
            else:
                mask = (16 if i < 24031 else 64) | (4 if i % 340 < 8 else 1 if i % 18 < 8 else 0)
        elif i <= 36000:
            j = i - 26501
            move = 128 if j % 640 < 25 else 64 if 315 <= j % 640 < 340 else 0
            mask = move | (4 if j % 330 < 8 else 1 if j % 20 < 8 else 0)
        elif i <= 39000:
            mask = 32  # Walk into the background after the cart fight.
        elif i <= 42000:
            mask = 64 | (4 if i % 330 < 8 else 1 if i % 20 < 8 else 0)
        elif i <= 46000:
            j = i - 42001
            move = 128 if j % 600 < 30 else 64 if 300 <= j % 600 < 320 else 0
            mask = move | (4 if j % 340 < 8 else 1 if j % 20 < 8 else 0)
        elif i <= 50000:
            j = i - 46001
            move = 96 if j < 28 else 64 if j % 500 < 140 else 0
            mask = move | (1 if j % 18 < 9 else 0)
        else:
            j = i - 50001
            move = 128 if j % 640 < 26 else 64 if 315 <= j % 640 < 333 else 0
            mask = move | (4 if j % 330 < 9 else 1 if j % 20 < 8 else 0)
        if forward_jumps and i > 59500:
            j = i - 59501
            phase = j % 600
            # Recenter at the mouth, head up, then sweep left and retry Up.
            move = 64 if phase < 75 else 32 if phase < 410 else 128 if phase < 470 else 32
            mask = move | (1 if j % 20 < 8 else 0)
        if forward_jumps and 7300 <= i < 7800:
            mask = 64 | (2 if i >= 7400 and (i - 7400) % 120 < 8 else 0)
        if forward_jumps and 12201 <= i <= 17000 and (i - 12201) % 211 < 5:
            mask |= 2  # Pulse Jump while holding Right on the platform approach.
        yield mask | 6144


def execute(exe, eeprom, masks, capture=None):
    # Bit 10 suppresses rendering and requests a one-byte frame acknowledgement.
    data = ''.join(f'{mask | (0 if i == capture else 1024)}\n' for i, mask in enumerate(masks))
    return subprocess.run([str(exe), '--play-stream', '--eeprom', str(eeprom)],
                          cwd=ROOT, input=data.encode('ascii'), capture_output=True, timeout=120)


def save_png(path, frame):
    width = PPM_HEADERS.get(frame[:PPM_HEADER_SIZE])
    pixels = frame[PPM_HEADER_SIZE:]
    if width is None or len(pixels) != width * 224 * 3:
        raise ValueError('Replay did not return a complete screenshot')

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))

    stride = width * 3
    rows = b''.join(b'\0' + pixels[i:i + stride] for i in range(0, len(pixels), stride))
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, 224, 8, 2, 0, 0, 0))
                     + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def record_stop(exe, eeprom, output, seed, masks, result):
    completed = len(result.stdout)
    folder = output / f'{datetime.now(timezone.utc):%Y%m%dT%H%M%S%fZ}-seed-{seed}'
    folder.mkdir(parents=True)
    # Include the failing input, but not the unused remainder of the scenario.
    report = {'seed': seed, 'completed_frames': completed, 'exit_code': result.returncode,
              'guest_error': result.stderr.decode(errors='replace').strip(),
              'failing_input_mask': masks[completed] if completed < len(masks) else None,
              'mask_bits': {'attack': 1, 'jump': 2, 'magic': 4, 'down': 16, 'up': 32,
                            'right': 64, 'left': 128, 'start': 256, 'coin': 512, 'lock_magic': 2048, 'lock_health': 4096},
              'inputs': masks[:completed + 1]}
    report_path = folder / 'replay.txt'
    report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'Stop after {completed} frames: {report["guest_error"] or "no guest diagnostic"}', flush=True)
    print(f'Replay report: {report_path}', flush=True)
    if completed:
        try:
            replay = execute(exe, eeprom, masks[:completed], capture=completed - 1)
            if replay.returncode or not replay.stdout.startswith(b'\n' * (completed - 1)):
                raise ValueError('The input prefix did not replay to the same frame')
            screenshot = folder / 'last-frame.png'
            save_png(screenshot, replay.stdout[completed - 1:])
            print(f'Last successful frame: {screenshot}', flush=True)
        except (OSError, ValueError, subprocess.TimeoutExpired) as error:
            print(f'Screenshot unavailable: {error}', flush=True)

    return report


PUBLISH_BRANCH = 'arena/f3888df2-ga2-recomp'
PUBLISH_REPORT = Path('playtest-reports/ga2-debug.txt')


def git(*args, capture=False):
    return subprocess.run(['git', *args], cwd=ROOT, check=True, text=True,
                          capture_output=capture).stdout


def publish_report(bundle):
    branch = git('branch', '--show-current', capture=True).strip()
    if branch != PUBLISH_BRANCH:
        raise ValueError(f'Publishing requires branch {PUBLISH_BRANCH}; current branch is {branch or "detached"}. No report was committed.')
    path = PUBLISH_REPORT.as_posix()
    if git('status', '--porcelain', '--', path, capture=True).strip():
        raise ValueError(f'{path} already has local changes; save them before publishing.')
    report = ROOT / PUBLISH_REPORT
    report.parent.mkdir(parents=True, exist_ok=True)
    data = bundle.read_bytes()
    if not report.exists() or report.read_bytes() != data:
        report.write_bytes(data)
        git('add', '--', path)
        git('commit', '--only', '-m', 'Report automated GA2 playtest stops', '--', path)
    # Also retry a previous push if the report is already committed.
    git('push', 'origin', PUBLISH_BRANCH)
    print(f'Published only {path} on {PUBLISH_BRANCH}.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('eeprom', type=Path)
    parser.add_argument('--exe', type=Path, default=default_exe())
    parser.add_argument('--seed', type=int, default=1)
    parser.add_argument('--runs', type=int, default=8)
    parser.add_argument('--frames', type=int, default=4000)
    parser.add_argument('--output', type=Path, default=ROOT / 'build/playtest')
    parser.add_argument('--replay', type=Path, help='replay inputs from a previous replay.txt')
    parser.add_argument('--practice-route', action='store_true',
                        help='try the experimental Stern route with health and magic locked')
    parser.add_argument('--forward-combat', action='store_true',
                        help='run a fixed Stern route that walks right and pulses Attack')
    parser.add_argument('--snapshots', type=int, nargs='+', default=[], metavar='FRAME',
                        help='save PNGs at zero-based frame indices during each run')
    parser.add_argument('--publish', action='store_true',
                        help='commit and push only the text report to the active GA2 branch if stops are found')
    args = parser.parse_args()
    if not 1 <= args.runs <= 1000 or not 1 <= args.frames <= 100000:
        parser.error('expected 1–1000 runs and 1–100000 frames per run')
    try:
        exe, eeprom = args.exe.resolve(), args.eeprom.resolve()
        if eeprom.stat().st_size != 128:
            raise ValueError('EEPROM capture must be 128 bytes')
        if args.replay:
            report = json.loads(args.replay.read_text(encoding='utf-8'))
            scenarios = []
            for entry in report.get('stops', [report]):
                masks = entry['inputs']
                if not isinstance(masks, list) or not 1 <= len(masks) <= 100000 or any(
                        type(mask) is not int or not 0 <= mask <= 7167 or mask & 1024 for mask in masks):
                    raise ValueError('Invalid replay input masks')
                scenarios.append((int(entry['seed']), masks))
        elif args.practice_route:
            scenarios = [(args.seed, list(practice_clear_route(args.frames)))]
        elif args.forward_combat:
            scenarios = [(args.seed, forward_combat(args.frames))]
        else:
            scenarios = ((seed, scenario(seed, args.frames)) for seed in range(args.seed, args.seed + args.runs))
        if any(frame < 0 or frame >= args.frames for frame in args.snapshots):
            raise ValueError('Snapshot frames must be between zero and --frames minus one')
        stop_count = 0
        unique = {}
        args.output.mkdir(parents=True, exist_ok=True)
        bundle = args.output / 'ga2-debug.txt'

        def write_bundle():
            temporary = bundle.with_suffix('.tmp')
            temporary.write_text(json.dumps({'format': 1, 'stops': list(unique.values())}, indent=2) + '\n', encoding='utf-8')
            temporary.replace(bundle)

        write_bundle()
        for seed, masks in scenarios:
            print(f'Seed {seed}: running {len(masks)} frames', flush=True)
            result = execute(exe, eeprom, masks)
            for frame in sorted(set(args.snapshots)):
                if frame >= len(result.stdout):
                    break
                snapshot = execute(exe, eeprom, masks[:frame + 1], capture=frame)
                if snapshot.returncode or not snapshot.stdout.startswith(b'\n' * frame):
                    raise ValueError(f'Could not replay snapshot frame {frame}')
                path = args.output / f'seed-{seed}-frame-{frame}.png'
                save_png(path, snapshot.stdout[frame:])
                print(f'Snapshot: {path}', flush=True)
            if result.returncode or result.stdout != b'\n' * len(masks):
                stop_count += 1
                error = result.stderr.decode(errors='replace').strip()
                signature = '\n'.join(re.findall(r'^(?:Guest stopped|.*(?:callback|tail) target:).*$', error, re.MULTILINE)) or error or str(result.returncode)
                if signature in unique:
                    unique[signature]['occurrences'] += 1
                    print('Duplicate stop; keeping the first replay.', flush=True)
                else:
                    unique[signature] = record_stop(exe, eeprom, args.output, seed, masks, result)
                    unique[signature]['occurrences'] = 1
                write_bundle()
        print(f'Finished: {stop_count} stopped run(s), {len(unique)} unique.', flush=True)
        if unique:
            if args.publish:
                publish_report(bundle)
            else:
                print(f'Upload this one file: {bundle.resolve()}', flush=True)
        return int(stop_count != 0 and not args.publish)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(2, f'Playtest runner failed: {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
