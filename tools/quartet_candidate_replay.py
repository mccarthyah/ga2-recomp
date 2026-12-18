#!/usr/bin/env python3
"""Replay endpoint-byte candidates from an archived quartet sweep.

Records every frame's actor/shadow fields and candidate damage/counter bytes,
checks input, checkpoint, executable, EEPROM and endpoint hashes, and retains
exact inputs and endpoint screenshots/states. Screens are provisional native
observations, never validated survival, fall, landing or hardware oracles.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading
import zipfile

from autopilot import State
from play_ga2 import Guest, ROOT, default_exe
from quartet_damage_trace import COUNTER_OFFSETS, DAMAGE_OFFSETS, read_frames
from stress_native_play import save_png


def sha(data):
    return hashlib.sha256(data).hexdigest()


def replay(args, initial_frame, item):
    info, inputs = item
    name = info['name']
    rows = [tuple(map(int, line.split(b','))) for line in inputs.splitlines()]
    if sha(inputs) != info['input_sha256'] or len(rows) != args.frames or any(len(row) != 4 for row in rows):
        raise ValueError(f'{name}: malformed input or digest mismatch')
    if any(row[0] & 6144 or any(word & 256 for word in row) for row in rows):
        raise ValueError(f'{name}: lock or late Start in candidate segment')
    out = args.output / name
    out.mkdir()
    (out / 'inputs.txt').write_bytes(inputs)
    raw, errors = bytearray(), []
    action22, missing, outliers = [0] * 4, [0] * 4, [0] * 4
    actor_rows = []
    with tempfile.TemporaryDirectory(prefix='ga2-candidate-') as tmp:
        fifo, saved = Path(tmp) / 'ram.fifo', Path(tmp) / 'end.state'
        os.mkfifo(fifo)
        reader = threading.Thread(target=read_frames, args=(fifo, len(rows), raw, errors, DAMAGE_OFFSETS + COUNTER_OFFSETS), daemon=True)
        reader.start()
        env = {k: v for k, v in os.environ.items() if not k.startswith('GA2_')}
        env.update(GA2_STATE_STREAM='1', GA2_STATE_ALL_OBJECTS='1', GA2_LOAD_STATE=str(args.checkpoint.resolve()),
                   GA2_RAM_DUMP=f'{initial_frame}:{initial_frame+len(rows)-1}', GA2_RAM_DUMP_PATH=str(fifo),
                   GA2_SAVE_STATE=str(saved), GA2_SAVE_AFTER=str(initial_frame+len(rows)))
        guest = Guest(args.eeprom.resolve(), args.exe.resolve(), environment=env, state_stream=True)
        try:
            for frame, words in enumerate(rows, initial_frame + 1):
                image = guest.step(words)
                s = State(guest.state_line)
                data = [frame, s.scroll]
                for p in range(1, 5):
                    actor = (s.x, s.y, s.lane, s.state) if p == 1 else s.objs.get(2 * (p - 1), (None,) * 5)[1:]
                    shadow = s.objs.get(1 + 2 * (p - 1), (None,) * 5)[1:4]
                    action22[p - 1] += actor[3] == 22
                    missing[p - 1] += actor[3] is None or shadow[1] is None
                    outliers[p - 1] += shadow[1] is not None and shadow[1] > 400
                    data.extend((*actor, *shadow))
                actor_rows.append(data)
        finally:
            guest.close()
        reader.join(30)
        if reader.is_alive() or errors or len(raw) != 8 * len(rows):
            raise RuntimeError(f'{name}: incomplete RAM stream: {errors or "reader timed out"}')
        if not saved.exists() or sha(saved.read_bytes()) != info['state_sha256']:
            raise RuntimeError(f'{name}: endpoint checkpoint hash mismatch')
        (out / 'end.state').write_bytes(saved.read_bytes())
    if not image:
        raise RuntimeError(f'{name}: final input did not request a rendered image')
    width, rgb = image
    save_png(out / 'end.png', f'P6\n{width} 224\n255\n'.encode() + rgb)
    if sha((out / 'end.png').read_bytes()) != info['image_sha256']:
        raise RuntimeError(f'{name}: endpoint image hash mismatch')
    damage = b''.join(raw[i:i + 4] for i in range(0, len(raw), 8))
    counters = b''.join(raw[i + 4:i + 8] for i in range(0, len(raw), 8))
    (out / 'damage.bin').write_bytes(damage)
    (out / 'counters.bin').write_bytes(counters)
    with (out / 'actors.csv').open('w', newline='', encoding='ascii') as f:
        writer = csv.writer(f, lineterminator='\n')
        fields = ('body_x', 'body_y', 'lane', 'action', 'shadow_x', 'shadow_y', 'shadow_depth')
        writer.writerow(['frame', 'scroll'] + [f'p{p}_{field}' for p in range(1, 5) for field in fields])
        writer.writerows(actor_rows)
    first_zero = [next((initial_frame + i + 1 for i, v in enumerate(damage[p::4]) if v == 0), None) for p in range(4)]
    first_counter_change = [next((initial_frame + i + 1 for i, v in enumerate(counters[p::4]) if v != 2), None) for p in range(4)]
    return {'name': name, 'first_damage_zero': first_zero, 'first_counter_not_two': first_counter_change,
            'action_22_frames': action22, 'missing_actor_or_shadow_frames': missing, 'shadow_y_over_400_frames': outliers,
            'damage_sha256': sha(damage), 'counter_sha256': sha(counters), 'actor_sha256': sha((out / 'actors.csv').read_bytes()),
            'state_sha256': info['state_sha256'], 'input_sha256': info['input_sha256'], 'image_sha256': info['image_sha256'],
            'scroll': s.scroll, 'final_actors': actor_rows[-1][2:]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkpoint', type=Path, required=True)
    p.add_argument('--summary', type=Path, required=True)
    p.add_argument('--inputs', type=Path, required=True, help='ZIP of exact matrix inputs')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--exe', type=Path, default=default_exe())
    p.add_argument('--eeprom', type=Path, default=ROOT / 'ga2-settings.bin.txt')
    p.add_argument('--jobs', type=int, choices=range(1, 5), default=4)
    args = p.parse_args()
    meta = json.loads(args.summary.read_text())
    checkpoint = args.checkpoint.read_bytes()
    if (checkpoint[:17] != b'GA2-WORLD-STATE-2' or len(checkpoint) < 21 or
            sha(checkpoint) != meta['checkpoint_sha256'] or sha(args.exe.read_bytes()) != meta['executable_sha256'] or
            sha(args.eeprom.read_bytes()) != meta['eeprom_sha256']):
        p.error('checkpoint, executable or EEPROM does not match the sweep metadata')
    offset = int.from_bytes(checkpoint[17:21], 'little')
    if offset != meta['checkpoint_frame'] or meta['locks'] != 0:
        p.error('invalid sweep frame or lock setting')
    args.frames = meta['frames_per_case']
    selected = [x for x in meta['results'] if x['counter'] == [2] * 4 and all(x['hp'])]
    if not selected or any(Path(x['name']).name != x['name'] for x in selected):
        p.error('no safe-named endpoint-byte candidates')
    with zipfile.ZipFile(args.inputs) as archive:
        items = [(x, archive.read(x['name'] + '.txt')) for x in selected]
    args.output.mkdir(parents=True, exist_ok=False)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda item: replay(args, offset, item), items))
    summary = {'checkpoint_frame': offset, 'frames_per_case': args.frames, 'checkpoint_sha256': sha(checkpoint),
               'source_summary_sha256': sha(args.summary.read_bytes()), 'source_zip_sha256': sha(args.inputs.read_bytes()),
               'executable_sha256': sha(args.exe.read_bytes()), 'eeprom_sha256': sha(args.eeprom.read_bytes()),
               'selection': 'endpoint counters all 2 and positive candidate damage bytes', 'results': results,
               'qualification': 'Candidate bytes, action 22, positions and shadow outliers are unvalidated native screens, not life, fall, landing or hardware oracles.'}
    (args.output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(f'{len(results)} candidate replays matched their saved matrix endpoint hashes')


if __name__ == '__main__':
    main()
