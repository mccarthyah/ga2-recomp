import csv
import hashlib
import io
import json
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PREV = ROOT / 'playtest-checkpoints/quartet/dark-cave/branches/forward'
WAVE = ROOT / 'playtest-checkpoints/quartet/dark-cave-wave'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class DarkCaveWaveTests(unittest.TestCase):
    def verify_route(self, start, folder, labels):
        route = start
        for part in sorted((folder / 'segments').glob('*.txt')):
            first, end = map(int, part.stem.split('-'))
            self.assertEqual(len(route.splitlines()), first)
            route += part.read_bytes()
            state = (folder / f'checkpoints/{end}.state').read_bytes()
            self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
            self.assertEqual(int.from_bytes(state[17:21], 'little'), end)
            boot = folder / f'boot-to-{end}.txt'
            if boot.exists():
                self.assertEqual(route, boot.read_bytes())
                audit = json.loads((WAVE / f'traces/{end}-{labels}-audit.json').read_text())
                self.assertEqual((audit['input_sha256'], audit['final_state_sha256']), (sha(route), sha(state)))
                self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))
                self.assertEqual(audit['missing_player_slot_counts'], {'()': end - 3200})
        return route

    def test_boot_routes_and_candidate_bytes(self):
        baseline = (PREV / 'boot-to-57540.txt').read_bytes()
        forward = self.verify_route(baseline, WAVE / 'branches/forward', 'forward')
        alternate = self.verify_route(baseline, WAVE / 'branches/alternate', 'alternate')
        self.assertEqual(len(forward.splitlines()), 58040)
        self.assertEqual(len(alternate.splitlines()), 58640)
        route = self.verify_route(alternate, WAVE / 'branches/evasion', 'evasion')
        self.assertEqual(len(route.splitlines()), 60780)
        for frame, row in enumerate(route.splitlines(), 1):
            words = tuple(map(int, row.split(b',')))
            self.assertEqual(len(words), 4)
            self.assertFalse(words[0] & 6144, frame)
            if frame >= 3201:
                self.assertFalse(any(w & 256 for w in words), frame)
        damage = (WAVE / 'traces/60780-evasion-damage/player-damage-bytes.bin').read_bytes()
        counters = (WAVE / 'traces/60780-evasion-damage/player-counters.bin').read_bytes()
        summary = json.loads((WAVE / 'traces/60780-evasion-damage/summary.json').read_text())
        self.assertEqual(len(damage), 60780 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(sha(damage), summary['trace_sha256'])
        self.assertTrue(all(x > 0 for x in damage[3200 * 4:]))
        self.assertTrue(all(x == 2 for x in counters[3200 * 4:]))
        self.assertEqual(list(damage[-4:]), [1, 1, 2, 2])

    def test_second_60480_state_not_interchangeable(self):
        route = (WAVE / 'branches/evasion/boot-to-60180.txt').read_bytes()
        other = WAVE / 'branches/alternate-60480'
        self.assertNotEqual((other / 'checkpoints/60480.state').read_bytes(), (WAVE / 'branches/evasion/checkpoints/60480.state').read_bytes())
        route = self.verify_route(route, other, 'alternate-60480')
        self.assertEqual(len(route.splitlines()), 61380)
        damage = (WAVE / 'traces/61380-alternate-60480-damage/player-damage-bytes.bin').read_bytes()
        counters = (WAVE / 'traces/61380-alternate-60480-damage/player-counters.bin').read_bytes()
        summary = json.loads((WAVE / 'traces/61380-alternate-60480-damage/summary.json').read_text())
        self.assertEqual(len(damage), 61380 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(sha(damage), summary['trace_sha256'])
        self.assertTrue(all(x > 0 for x in damage[3200 * 4:]))
        self.assertTrue(all(x == 2 for x in counters[3200 * 4:]))
        self.assertEqual(list(damage[-4:]), [2, 4, 2, 2])
        trace = WAVE / 'traces/57540-61380-alternate-actors'
        actor = json.loads((trace / 'summary.json').read_text())
        self.assertEqual(actor['action_22_frames'], [0, 0, 0, 0])
        self.assertEqual(sha((trace / 'actors.csv').read_bytes()), actor['trace_sha256'])
        self.assertEqual(actor['expected_sha256'], sha((other / 'checkpoints/61380.state').read_bytes()))

    def test_transient_screen_and_neutral_diagnostic(self):
        for n in ('cave58640-aim3-damage', 'cave58640-aim1-damage'):
            data = (WAVE / 'traces' / n / 'player-damage-bytes.bin').read_bytes()
            self.assertEqual(data, bytes([2]) * (800 * 4))
        neutral = WAVE / 'traces/cave59440-neutral100-damage'
        damage = (neutral / 'player-damage-bytes.bin').read_bytes()
        self.assertEqual(damage[:20 * 4], bytes([2]) * 80)
        self.assertEqual(damage[20 * 4:], bytes([0]) * (80 * 4))
        trace = WAVE / 'traces/57540-60180-evasion-actors'
        summary = json.loads((trace / 'summary.json').read_text())
        self.assertEqual(summary['action_22_frames'], [0, 0, 0, 0])
        self.assertEqual(sha((trace / 'actors.csv').read_bytes()), summary['trace_sha256'])

    def test_archived_matrix_and_candidate_traces(self):
        matrices = list((WAVE / 'matrices').iterdir())
        self.assertGreaterEqual(len(matrices), 19)
        for folder in matrices:
            s = json.loads((folder / 'summary.json').read_text())
            with zipfile.ZipFile(folder / 'inputs.zip') as archive:
                self.assertEqual(set(archive.namelist()), {r['name'] + '.txt' for r in s['results']})
                for row in s['results']:
                    data = archive.read(row['name'] + '.txt')
                    self.assertEqual(sha(data), row['input_sha256'])
                    self.assertEqual(len(data.splitlines()), s['frames_per_case'])
        sources = {
            'cave57540-candidates': ROOT / 'playtest-checkpoints/quartet/dark-cave/matrices/cave57540-altB-200/inputs.zip',
            'cave57740-alt-traces': WAVE / 'matrices/cave57740-alt-300/inputs.zip',
            'cave57740-forward-traces': WAVE / 'matrices/cave57740-forward-300/inputs.zip',
            'cave58040-alt-traces': WAVE / 'matrices/cave58040-alt-300/inputs.zip',
            'cave58340-alt-traces': WAVE / 'matrices/cave58340-alt-300/inputs.zip',
            'cave59440-aim3-40-traces': WAVE / 'matrices/cave59440-aim3-40/inputs.zip',
            'cave59480-evasionB-traces': WAVE / 'matrices/cave59480-evasionB-150/inputs.zip',
            'cave59630-evasionB-traces': WAVE / 'matrices/cave59630-evasionB-250/inputs.zip',
            'cave59880-evasion-traces': WAVE / 'matrices/cave59880-evasion-300/inputs.zip',
            'cave60180-evasion-traces': WAVE / 'matrices/cave60180-evasion-300/inputs.zip',
            'cave60480-alt-traces': WAVE / 'matrices/cave60480-alt-200/inputs.zip',
            'cave60480-evasion-traces': WAVE / 'matrices/cave60480-evasion-300/inputs.zip',
            'cave60680-alt-traces': WAVE / 'matrices/cave60680-alt-250/inputs.zip',
            'cave60930-alt-traces': WAVE / 'matrices/cave60930-alt-250/inputs.zip',
            'cave61180-alt-traces': WAVE / 'matrices/cave61180-alt-200/inputs.zip',
        }
        self.assertEqual({p.name for p in (WAVE / 'screened').iterdir()}, set(sources))
        for folder in (WAVE / 'screened').iterdir():
            s = json.loads((folder / 'summary.json').read_text())
            self.assertEqual(sha(sources[folder.name].read_bytes()), s['source_zip_sha256'])
            with zipfile.ZipFile(folder / 'traces.zip') as archive:
                expected = {r['name'] + '/' + name for r in s['results'] for name in ('actors.csv', 'damage.bin', 'counters.bin')}
                self.assertEqual(set(archive.namelist()), expected)
                for row in s['results']:
                    name = row['name'] + '/'
                    damage = archive.read(name + 'damage.bin')
                    counters = archive.read(name + 'counters.bin')
                    actors = archive.read(name + 'actors.csv')
                    self.assertEqual(sha(damage), row['damage_sha256'])
                    self.assertEqual(sha(counters), row['counter_sha256'])
                    self.assertEqual(sha(actors), row['actor_sha256'])
                    self.assertEqual(len(damage), 4 * s['frames_per_case'])
                    self.assertEqual(len(counters), len(damage))
                    parsed = list(csv.DictReader(io.StringIO(actors.decode('ascii'))))
                    self.assertEqual(len(parsed), s['frames_per_case'])
                    self.assertEqual([sum(x[f'p{p}_action'] == '22' for x in parsed) for p in range(1, 5)], row['action_22_frames'])
                    for p in range(4):
                        first_zero = next((s['checkpoint_frame'] + i + 1 for i, val in enumerate(damage[p::4]) if val == 0), None)
                        first_changed = next((s['checkpoint_frame'] + i + 1 for i, val in enumerate(counters[p::4]) if val != 2), None)
                        self.assertEqual(first_zero, row['first_damage_zero'][p])
                        self.assertEqual(first_changed, row['first_counter_not_two'][p])


if __name__ == '__main__':
    unittest.main()
