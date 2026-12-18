import csv
import hashlib
import json
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'playtest-checkpoints/quartet/ice-crossing'
CAVE = ROOT / 'playtest-checkpoints/quartet/dark-cave'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class DarkCaveTests(unittest.TestCase):
    def test_verified_boot_route(self):
        route = (BASE / 'boot-to-54740-next.txt').read_bytes()
        route += (BASE / 'probes/54740-55040-exploratory.txt').read_bytes()
        route += (BASE / 'probes/55040-55340-exploratory.txt').read_bytes()
        self.assertEqual(route, (CAVE / 'boot-to-55340.txt').read_bytes())
        self.assertEqual(sha(route), '372f9d8413856b382847f83041ec8da9f879553a6b9e265b315b03e509ac0472')
        for segment in sorted((CAVE / 'segments').glob('*.txt')):
            start, end = map(int, segment.stem.split('-'))
            self.assertEqual(len(route.splitlines()), start)
            route += segment.read_bytes()
            self.assertEqual(len(route.splitlines()), end)
            state = (CAVE / 'checkpoints' / f'{end}.state').read_bytes()
            self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
            self.assertEqual(int.from_bytes(state[17:21], 'little'), end)
            boot = CAVE / f'boot-to-{end}.txt'
            if boot.exists():
                self.assertEqual(route, boot.read_bytes())
                audit = json.loads((CAVE / f'traces/{end}-audit.json').read_text())
                self.assertEqual(audit['input_sha256'], sha(route))
                self.assertEqual(audit['final_state_sha256'], sha(state))
                self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))
                self.assertEqual(audit['missing_player_slot_counts'], {'()': end - 3200})
        for frame, line in enumerate(route.splitlines(), 1):
            words = tuple(map(int, line.split(b',')))
            self.assertEqual(len(words), 4)
            self.assertFalse(words[0] & 6144)
            if frame >= 3201:
                self.assertFalse(any(x & 256 for x in words))

    def test_traces_match_full_replay(self):
        for end in (55340, 55640, 55940, 56090, 56490):
            trace = CAVE / f'traces/{end}-damage'
            damage = (trace / 'player-damage-bytes.bin').read_bytes()
            counters = (trace / 'player-counters.bin').read_bytes()
            summary = json.loads((trace / 'summary.json').read_text())
            self.assertEqual(len(damage), end * 4)
            self.assertEqual(len(counters), len(damage))
            self.assertEqual(sha(damage), summary['trace_sha256'])
            self.assertEqual(sha(counters), summary['counter_trace_sha256'])
            self.assertTrue(all(value > 0 for value in damage[3200 * 4:]))
            self.assertTrue(all(value == 2 for value in counters[3200 * 4:]))
            shadow = (CAVE / f'traces/{end}-shadow/shadow-y-u16le.bin').read_bytes()
            shadow_summary = json.loads((CAVE / f'traces/{end}-shadow/summary.json').read_text())
            self.assertEqual(len(shadow), end * 8)
            self.assertEqual(sha(shadow), shadow_summary['trace_sha256'])
            self.assertTrue(all(not v['missing_intervals'] for v in shadow_summary['players'].values()))
        full_damage = (CAVE / 'traces/56490-damage/player-damage-bytes.bin').read_bytes()
        full_counters = (CAVE / 'traces/56490-damage/player-counters.bin').read_bytes()
        for start, end in ((55340, 55540), (55540, 55640), (55640, 55790), (55790, 55940), (55940, 56090), (56090, 56240), (56240, 56490)):
            trace = CAVE / f'traces/{start}-{end}'
            summary = json.loads((trace / 'summary.json').read_text())
            damage = (trace / 'player-damage-bytes.bin').read_bytes()
            counters = (trace / 'player-counters.bin').read_bytes()
            self.assertEqual(damage, full_damage[start * 4:end * 4])
            self.assertEqual(counters, full_counters[start * 4:end * 4])
            self.assertEqual(summary['input_sha256'], sha((CAVE / f'segments/{start}-{end}.txt').read_bytes()))
            self.assertEqual(summary['expected_sha256'], sha((CAVE / f'checkpoints/{end}.state').read_bytes()))

    def test_actor_22_is_not_a_standalone_life_oracle(self):
        folder = CAVE / 'traces/55340-56490-actors'
        summary = json.loads((folder / 'summary.json').read_text())
        data = (folder / 'actors.csv').read_bytes()
        self.assertEqual(summary['trace_sha256'], sha(data))
        self.assertEqual(summary['action_22_frames'], [23, 106, 0, 130])
        with (folder / 'actors.csv').open(newline='') as f:
            rows = {int(row['frame']): row for row in csv.DictReader(f)}
        self.assertEqual(len(rows), 1150)
        for p in (2, 4):
            self.assertEqual(rows[56309][f'p{p}_action'], '22')
            self.assertEqual(rows[56414][f'p{p}_action'], '22')
            self.assertEqual(rows[56415][f'p{p}_action'], '1')
        neutral = CAVE / 'traces/56490-neutral300-damage'
        result = json.loads((neutral / 'summary.json').read_text())
        self.assertEqual([result['counters'][str(p)]['transitions'][-1] for p in range(1, 5)],
                         [[162, 1], [174, 1], [191, 1], [212, 1]])

    def test_alternative_checkpoint_and_actor_screen(self):
        branch = CAVE / 'branches/alternate'
        route = (CAVE / 'boot-to-56090.txt').read_bytes() + (CAVE / 'segments/56090-56240.txt').read_bytes()
        for segment in sorted((branch / 'segments').glob('*.txt')):
            start, end = map(int, segment.stem.split('-'))
            self.assertEqual(len(route.splitlines()), start)
            route += segment.read_bytes()
            state = (branch / f'checkpoints/{end}.state').read_bytes()
            self.assertEqual(int.from_bytes(state[17:21], 'little'), end)
            self.assertEqual(route, (branch / f'boot-to-{end}.txt').read_bytes())
            audit = json.loads((branch / f'traces/{end}-audit.json').read_text())
            self.assertEqual(audit['input_sha256'], sha(route))
            self.assertEqual(audit['final_state_sha256'], sha(state))
            self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))
        for name in ('56240-actor-common64-p3128-p24-s5-a2',):
            summary = json.loads((CAVE / 'traces' / name / 'summary.json').read_text())
            self.assertEqual(summary['action_22_frames'], [0, 0, 0, 0])
        for name in ('cave56490-alt-actor-common64-p380-p24-s5-a3', 'cave56640-alt-actor-common64-p364-p24-s0-a3'):
            trace = branch / 'traces' / name
            summary = json.loads((trace / 'summary.json').read_text())
            self.assertEqual(summary['action_22_frames'], [0, 0, 0, 0])
            self.assertEqual(sha((trace / 'actors.csv').read_bytes()), summary['trace_sha256'])
        damage = (branch / 'traces/56840-damage/player-damage-bytes.bin').read_bytes()
        counters = (branch / 'traces/56840-damage/player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 56840 * 4)
        self.assertTrue(all(value > 0 for value in damage[3200 * 4:]))
        self.assertTrue(all(value == 2 for value in counters[3200 * 4:]))

    def test_forward_branch(self):
        alt = CAVE / 'branches/alternate'
        branch = CAVE / 'branches/forward'
        route = (alt / 'boot-to-56640.txt').read_bytes()
        for segment in sorted((branch / 'segments').glob('*.txt')):
            start, end = map(int, segment.stem.split('-'))
            self.assertEqual(len(route.splitlines()), start)
            route += segment.read_bytes()
            state = (branch / f'checkpoints/{end}.state').read_bytes()
            self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
            self.assertEqual(int.from_bytes(state[17:21], 'little'), end)
            boot = branch / f'boot-to-{end}.txt'
            if boot.exists():
                self.assertEqual(route, boot.read_bytes())
                audit = json.loads((branch / f'traces/{end}-audit.json').read_text())
                self.assertEqual((audit['input_sha256'], audit['final_state_sha256']), (sha(route), sha(state)))
                self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))
        self.assertEqual(sha(route), '4c16e9fb2d8b184c4c21a222c29565e764af9b4712d1bdf42ac8523b0f20eeef')
        full = branch / 'traces/57540-damage'
        damage = (full / 'player-damage-bytes.bin').read_bytes()
        counters = (full / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 57540 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(sha(damage), '41f7725e0ec3052bf5c3e1cd402b3bf8134451a6d8dd00142ec483c9e006bd7f')
        self.assertTrue(all(x > 0 for x in damage[3200 * 4:]))
        self.assertTrue(all(x == 2 for x in counters[3200 * 4:]))
        for start, end in ((56840, 57090), (57090, 57290), (57290, 57540)):
            trace = branch / f'traces/{start}-{end}-damage'
            self.assertEqual((trace / 'player-damage-bytes.bin').read_bytes(), damage[start * 4:end * 4])
            self.assertEqual((trace / 'player-counters.bin').read_bytes(), counters[start * 4:end * 4])
        for name in ('55340-57090-actors', '57090-57290-actors', '57290-57540-actors'):
            trace = branch / 'traces' / name
            summary = json.loads((trace / 'summary.json').read_text())
            self.assertEqual(summary['action_22_frames'], [0, 0, 0, 0])
            self.assertEqual(sha((trace / 'actors.csv').read_bytes()), summary['trace_sha256'])

    def test_archived_matrix_inputs(self):
        matrices = list((CAVE / 'matrices').iterdir())
        self.assertGreaterEqual(len(matrices), 12)
        for folder in matrices:
            summary = json.loads((folder / 'summary.json').read_text())
            with zipfile.ZipFile(folder / 'inputs.zip') as archive:
                self.assertEqual(set(archive.namelist()), {r['name'] + '.txt' for r in summary['results']})
                for result in summary['results']:
                    data = archive.read(result['name'] + '.txt')
                    self.assertEqual(len(data.splitlines()), summary['frames_per_case'])
                    self.assertEqual(sha(data), result['input_sha256'])


if __name__ == '__main__':
    unittest.main()
