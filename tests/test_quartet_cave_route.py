import hashlib
import json
from pathlib import Path
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from boss_bar_observation import observe_bar, read_native_png

QUARTET = ROOT / 'playtest-checkpoints/quartet'
CAVE = QUARTET / 'cave-route'
EVIDENCE = ROOT / 'playtest-reports/evidence/quartet-cave-route'


class CaveRouteTests(unittest.TestCase):
    def test_boot_route_and_damage_trace(self):
        prefix = (QUARTET / 'boss-wave/boot-to-30120.txt').read_bytes()
        segments = b''.join(p.read_bytes() for p in sorted((CAVE / 'segments').glob('*.txt')))
        boot = (CAVE / 'boot-to-35520.txt').read_bytes()
        self.assertEqual(boot, prefix + segments)
        self.assertEqual(len(boot.splitlines()), 35520)
        self.assertEqual(hashlib.sha256(boot).hexdigest(),
                         '6cd23431b7f83b78075cfe723983fbe718e3c38840b18fad5be51fee49422822')
        for frame, line in enumerate(boot.splitlines(), 1):
            words = tuple(map(int, line.split(b',')))
            self.assertEqual(len(words), 4)
            self.assertEqual(words[0] & 6144, 0, f'lock at frame {frame}')
            if frame >= 3201:
                self.assertFalse(any(word & 256 for word in words), f'late Start at frame {frame}')
        state = (CAVE / 'checkpoints/35520.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 35520)
        self.assertEqual(hashlib.sha256(state).hexdigest(),
                         '3137e71070aaed295d795bcaa1fb41d01211d3dbd6acd70059728326a7120e77')
        trace = CAVE / 'traces/cave35520'
        damage = (trace / 'player-damage-bytes.bin').read_bytes()
        counters = (trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 35520 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(hashlib.sha256(damage).hexdigest(),
                         'dc07cda5a1a771de18dad41aa4be92b887de66ed0aafb76bd16392b24cf9c4de')
        self.assertTrue(all(value > 0 for value in damage[3200 * 4:]))
        self.assertTrue(all(value == 2 for value in counters[3200 * 4:]))
        self.assertEqual(list(damage[-4:]), [2, 2, 2, 2])

    def test_cave_crossing_is_not_mistaken_for_positive_damage(self):
        full = (CAVE / 'boot-to-36520-crossing.txt').read_bytes()
        prefix = (CAVE / 'boot-to-35520.txt').read_bytes()
        inputs = (CAVE / 'followups/35520-crossing-attempt.txt').read_bytes()
        inputs += (CAVE / 'followups/35920-right.txt').read_bytes()
        self.assertEqual(full, prefix + inputs)
        trace = CAVE / 'traces/cave36520-crossing/player-damage-bytes.bin'
        data = trace.read_bytes()
        self.assertEqual(len(data), 36520 * 4)
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         'c1afc70f6e759cc9c3691646bcdbc6dcf4ffcc8d3b9c15aae15d97507faa948d')
        self.assertEqual(data[(36515 - 1) * 4 + 2], 0)
        self.assertEqual(list(data[-4:]), [2, 2, 0, 2])

    def test_alternative_crossing_trace(self):
        boot = (CAVE / 'boot-to-36520-alt.txt').read_bytes()
        self.assertEqual(boot, (CAVE / 'boot-to-35520.txt').read_bytes() +
                         (CAVE / 'followups/35520-crossing-attempt.txt').read_bytes() +
                         (CAVE / 'followups/35920-alt.txt').read_bytes())
        self.assertEqual(hashlib.sha256(boot).hexdigest(),
                         'b2e12b035b7d04bc56afaaa20b5228e44ad9bd7e9ca8bb2253e621cb5a111d46')
        damage = (CAVE / 'traces/cave36520-alt/player-damage-bytes.bin').read_bytes()
        counters = (CAVE / 'traces/cave36520-alt/player-counters.bin').read_bytes()
        self.assertEqual(hashlib.sha256(damage).hexdigest(),
                         'fa2afb275f15b75921c4f11580b66fdb1e0464e78a00376ebfb21ebec23489dd')
        self.assertEqual(len(damage), 36520 * 4)
        self.assertTrue(all(x > 0 for x in damage[3200 * 4:]))
        self.assertTrue(all(x == 2 for x in counters[3200 * 4:]))
        self.assertEqual(list(damage[-4:]), [2, 2, 2, 2])

    def test_native_bar_observations_and_missing_bar_guard(self):
        expected = {30320: 131, 30520: 122, 30720: 122, 30920: 113,
                    31120: 65, 31320: 39, 31520: 30, 31720: 21, 31920: 8, 32120: 0}
        observations = json.loads((EVIDENCE / 'bar-observations.json').read_text())
        self.assertEqual({o['frame']: o['yellow_pixels'] for o in observations}, expected)
        for frame, count in expected.items():
            self.assertEqual(observe_bar(read_native_png(EVIDENCE / f'{frame}.png'))['yellow_pixels'], count)
        with self.assertRaises(ValueError):
            observe_bar(read_native_png(EVIDENCE / '33320.png'))
        with self.assertRaises(ValueError):
            observe_bar(b'bad length')

    def test_archived_inputs_match_summaries(self):
        folders = list((CAVE / 'matrices').iterdir())
        self.assertEqual(len(folders), 17)
        count = 0
        for folder in folders:
            summary = json.loads((folder / 'summary.json').read_text())
            with zipfile.ZipFile(folder / 'inputs.zip') as archive:
                self.assertEqual(set(archive.namelist()), {r['name'] + '.txt' for r in summary['results']})
                for row in summary['results']:
                    data = archive.read(row['name'] + '.txt')
                    self.assertEqual(len(data.splitlines()), summary['frames_per_case'])
                    self.assertEqual(hashlib.sha256(data).hexdigest(), row['input_sha256'])
                    count += 1
        self.assertEqual(count, 1176)


if __name__ == '__main__':
    unittest.main()
