#!/usr/bin/env python3
"""Reproducible native jump probes; telemetry is not a fall/glitch verdict."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import sys

from probe_scene2 import State, guest, save_png

ROOT = Path(__file__).resolve().parent.parent
SCENARIOS = {
    'stern-interior': {
        'checkpoint': 'playtest-checkpoints/jump-matrix/stern-interior-final-approach.state',
        'character': 'Stern', 'physical_pad': 1, 'location': 'Stage 4 ship interior, final approach to the far bank',
        'lead': 0, 'control_approach': 5, 'carry': 85, 'settle': 65,
        'caveat': 'Enemies are present. Documented baseline: right 5, right+jump 7, right 85, neutral 65.',
    },
    'dora-forest': {
        'checkpoint': 'playtest-checkpoints/solo/dora/upper-forest-stair.state',
        'character': 'Dora', 'physical_pad': 1, 'location': 'Forest upper stair, near gap',
        'lead': 12, 'control_approach': 13, 'carry': 45, 'settle': 60,
        'caveat': 'Checkpoint starts on the stair with nearby enemies; neutral lead-in may not produce a settled stance.',
    },
    'goah-trix-forest': {
        'checkpoint': 'playtest-checkpoints/pairs/34/forest-ledge.state',
        'character': 'Goah', 'physical_pad': 3, 'location': 'Co-op forest ledge, Goah above Trix',
        'lead': 12, 'control_approach': 13, 'carry': 45, 'settle': 60,
        'other_pads': [4],
        'caveat': 'Goah receives the test inputs on pad 3; Trix on pad 4 remains neutral. Enemies and the second hero can affect results.',
    },
    'goah-trix-both-forest': {
        'checkpoint': 'playtest-checkpoints/pairs/34/forest-ledge.state',
        'character': 'Goah', 'physical_pad': 3, 'location': 'Co-op forest ledge, Goah above Trix',
        'lead': 12, 'control_approach': 13, 'carry': 45, 'settle': 60,
        'other_pads': [4], 'mirror_pads': [4],
        'caveat': 'The same test inputs are applied to Goah on pad 3 and Trix on pad 4. Both may interact with enemies and terrain.',
    },
    'trix-forest': {
        'checkpoint': 'playtest-checkpoints/solo/trix/upper-forest-stair.state',
        'character': 'Trix', 'physical_pad': 1, 'location': 'Forest upper ledge, near gap',
        'lead': 12, 'control_approach': 13, 'carry': 45, 'settle': 60,
        'caveat': 'Checkpoint includes nearby enemies; GO Right is visible at the starting ledge.',
    },
}
DIRECTIONS = {'right': 64, 'down-right': 80, 'up-right': 96}


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def checkpoint_frame(path):
    with path.open('rb') as f:
        h = f.read(21)
    if len(h) != 21 or h[:17] != b'GA2-WORLD-STATE-2':
        raise ValueError('requires a v2 native checkpoint')
    return int.from_bytes(h[17:21], 'little')


def unique_ints(value, minimum, maximum):
    try:
        parsed = [int(x) for x in value.split(',')]
    except ValueError as exc:
        raise argparse.ArgumentTypeError('expected comma-separated integers') from exc
    if not parsed or len(set(parsed)) != len(parsed) or any(not minimum <= x <= maximum for x in parsed):
        raise argparse.ArgumentTypeError(f'expected unique integers from {minimum} to {maximum}')
    return parsed


def case_specs(scenario, approaches, directions, jump_lengths):
    lead, control, carry, settle = (scenario[k] for k in ('lead', 'control_approach', 'carry', 'settle'))
    prefix = [[lead, 0]] if lead else []
    for direction in directions:
        mask = DIRECTIONS[direction]
        # A no-jump control has the same timeline as the baseline jump.
        yield {'id': f'{direction}-control', 'direction': direction, 'approach': control,
               'jump_frames': 0, 'segments': prefix + [[control, mask], [7, mask], [carry, mask], [settle, 0]]}
        for approach in approaches:
            for jump in jump_lengths:
                segments = list(prefix)
                if approach:
                    segments.append([approach, mask])
                segments += [[jump, mask | 2], [carry, mask], [settle, 0]]
                yield {'id': f'{direction}-a{approach:02d}-j{jump:02d}', 'direction': direction,
                       'approach': approach, 'jump_frames': jump, 'segments': segments}


def words(segments, locks, pad=1, mirror_pads=()):
    """Emit four exact native pad words; P1 carries global flags."""
    players = (pad, *mirror_pads)
    if len(set(players)) != len(players) or any(p not in (1, 2, 3, 4) for p in players):
        raise ValueError('pads must be distinct and in the range 1–4')
    sequence = [mask for length, mask in segments for _ in range(length)]
    for i, mask in enumerate(sequence):
        pads = [0, 0, 0, 0]
        for player in (pad, *mirror_pads):
            pads[player - 1] = mask
        pads[0] |= locks | (0 if i == len(sequence) - 1 else 1024)
        yield tuple(pads)


def signed16(value):
    return value - 65536 if value >= 32768 else value


def sample(state, pad=1, other_pads=()):
    shadow = state.objs.get(1 + 2 * (pad - 1))
    actor = state.objs.get(2 * (pad - 1)) if pad != 1 else None
    if pad == 1:
        x, y, lane, status = signed16(state.x), signed16(state.y), state.lane, state.state
    elif actor:
        _, x, y, lane, status = actor
        y = signed16(y)
    else:
        x = y = lane = status = None
    result = {'x': x, 'y': y, 'lane': lane, 'state': status, 'scroll': state.scroll,
              'shadow_present': shadow is not None, 'shadow': list(shadow) if shadow else None}
    if other_pads:
        result['other_pads'] = {str(p): {'actor': list(state.objs[2 * (p - 1)]) if 2 * (p - 1) in state.objs else None,
                                         'shadow': list(state.objs[1 + 2 * (p - 1)]) if 1 + 2 * (p - 1) in state.objs else None}
                                for p in other_pads}
    return result


def execute(args, scenario, spec, frame_start, dest):
    case_dir = dest / spec['id']
    case_dir.mkdir(parents=True, exist_ok=True)
    sequence = list(words(spec['segments'], 6144 if args.locks == 'on' else 0,
                          scenario['physical_pad'], scenario.get('mirror_pads', ())))
    log = case_dir / 'inputs.txt'
    image = case_dir / 'last.png'
    save = case_dir / 'end.state'
    env = {'GA2_LOAD_STATE': str(args.checkpoint.resolve()), 'GA2_STATE_ALL_OBJECTS': '1',
           'GA2_SAVE_STATE': str(save.resolve()), 'GA2_SAVE_AFTER': str(frame_start + len(sequence))}
    native = guest(args, **env)
    observations, last = [], None
    failure = None
    try:
        with log.open('w', encoding='ascii') as stream:
            for i, pads in enumerate(sequence):
                stream.write(','.join(map(str, pads)) + '\n')
                try:
                    rgb = native.step(pads)
                except RuntimeError as error:
                    failure = str(error)
                    break
                state = State(native.state_line)
                info = sample(state, scenario['physical_pad'], scenario.get('other_pads', ()))
                if i == 0 or i == len(sequence)-1 or (i + 1) % args.sample_every == 0:
                    observations.append({'relative_frame': i + 1, **info})
                last = info
                if rgb is not None:
                    width, pixels = rgb
                    save_png(image, f'P6\n{width} 224\n255\n'.encode() + pixels)
    finally:
        native.close()
    return {**spec, 'status': 'native_stop' if failure else 'completed', 'error': failure,
            'frame_start': frame_start, 'planned_frames': len(sequence),
            'completed_frames': i if failure else len(sequence), 'final': last,
            'samples': observations, 'inputs_sha256': sha256(log),
            'end_state_sha256': sha256(save) if save.exists() else None,
            'last_image': str(image.relative_to(dest)) if image.exists() else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenario', choices=SCENARIOS)
    parser.add_argument('--exe', type=Path, default=ROOT / 'build/ga2_boot')
    parser.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    parser.add_argument('--checkpoint', type=Path, help='optional exact checkpoint override')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--locks', choices=('on', 'off'), default='on')
    parser.add_argument('--approaches', type=lambda s: unique_ints(s, 0, 90), default=[0,3,5,7,10,13,16,20])
    parser.add_argument('--directions', default='right,up-right,down-right')
    parser.add_argument('--jump-lengths', type=lambda s: unique_ints(s, 1, 30), default=[3,7,11])
    parser.add_argument('--case', help='run just one named case; see matrix.json IDs')
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--sample-every', type=int, default=20)
    args = parser.parse_args()
    if args.jobs < 1 or args.jobs > 4 or args.sample_every < 1:
        parser.error('jobs must be 1–4 and sample-every must be positive')
    scenario = SCENARIOS[args.scenario]
    args.checkpoint = args.checkpoint or ROOT / scenario['checkpoint']
    if not args.exe.is_file() or not args.eeprom.is_file() or not args.checkpoint.is_file() or not (ROOT / 'build/program.bin').is_file():
        parser.error('native executable, EEPROM, checkpoint and build/program.bin must exist')
    directions = args.directions.split(',')
    if len(set(directions)) != len(directions) or any(d not in DIRECTIONS for d in directions):
        parser.error('directions must be unique right, up-right, and/or down-right')
    cases = list(case_specs(scenario, args.approaches, directions, args.jump_lengths))
    if args.case:
        cases = [case for case in cases if case['id'] == args.case]
        if not cases: parser.error('case ID does not match the configured sweep')
    args.output.mkdir(parents=True, exist_ok=True)
    # Existing trial directories are never silently overwritten: a rerun should
    # be independently comparable and must use a fresh output location.
    if (args.output / 'matrix.json').exists() or any((args.output / c['id']).exists() for c in cases):
        parser.error('output already contains a matrix or trial directory')
    start = checkpoint_frame(args.checkpoint)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda c: execute(args, scenario, c, start, args.output), cases))
    matrix = {'schema': 1, 'scenario': args.scenario, 'description': scenario,
              'checkpoint': str(args.checkpoint.relative_to(ROOT) if args.checkpoint.is_relative_to(ROOT) else args.checkpoint),
              'checkpoint_sha256': sha256(args.checkpoint), 'checkpoint_frame': start,
              'eeprom_sha256': sha256(args.eeprom), 'executable_sha256': sha256(args.exe),
              'program_sha256': sha256(ROOT / 'build/program.bin'), 'practice_locks': args.locks,
              'mame_reference': None, 'interpretation': 'Telemetry and RGB captures are observations, not automatic fall or glitch verdicts.',
              'results': results}
    (args.output / 'matrix.json').write_text(json.dumps(matrix, indent=2) + '\n', encoding='utf-8')
    stopped = sum(r['status'] != 'completed' for r in results)
    print(f"{args.scenario}: {len(results)} cases, {stopped} native stops; results in {args.output}", flush=True)
    if stopped: sys.exit(1)


if __name__ == '__main__':
    main()
