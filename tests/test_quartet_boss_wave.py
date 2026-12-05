import hashlib
import json
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
QUARTET = ROOT / 'playtest-checkpoints/quartet'
BOSS = QUARTET / 'boss-wave'


class BossWaveTests(unittest.TestCase):
    def test_boot_route_and_candidate_traces(self):
        prefix = (QUARTET / 'prison-search/boot-to-27220.txt').read_bytes()
        segments = b''.join(p.read_bytes() for p in sorted((BOSS / 'segments').glob('*.txt')))
        boot = (BOSS / 'boot-to-30120.txt').read_bytes()
        self.assertEqual(boot, prefix + segments)
        self.assertEqual(len(boot.splitlines()), 30120)
        self.assertEqual(hashlib.sha256(boot).hexdigest(),
                         'd13f00e8d671d9ff1e3224f6fd0e7a38ef820fcbb13ad38ca293b5d30bb4854a')
        for frame, line in enumerate(boot.splitlines(), 1):
            words = tuple(map(int, line.split(b',')))
            self.assertEqual(len(words), 4)
            self.assertEqual(words[0] & 6144, 0, f'lock at frame {frame}')
            if frame >= 3201:
                self.assertFalse(any(word & 256 for word in words), f'late Start at frame {frame}')
        state = (BOSS / 'checkpoints/30120.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 30120)
        self.assertEqual(hashlib.sha256(state).hexdigest(),
                         '6cb4189f6b6388edcd1086a98ebdc63a93f8d376f48206e88955e2db02c67c58')
        trace = BOSS / 'traces/30120'
        damage = (trace / 'player-damage-bytes.bin').read_bytes()
        counters = (trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 30120 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(hashlib.sha256(damage).hexdigest(),
                         'ef8da2bc9699636fd6cdb01ff690500b732ed956a9dcf3ce4e24567024c906bb')
        self.assertTrue(all(value > 0 for value in damage[3200 * 4:]))
        self.assertTrue(all(value == 2 for value in counters[3200 * 4:]))
        self.assertEqual(list(damage[-4:]), [2, 2, 2, 2])

    def test_archived_trial_inputs_match_summaries(self):
        count = 0
        folders = list((BOSS / 'matrices').iterdir())
        self.assertEqual(len(folders), 19)
        for folder in folders:
            summary = json.loads((folder / 'summary.json').read_text())
            with zipfile.ZipFile(folder / 'inputs.zip') as archive:
                self.assertEqual(set(archive.namelist()), {r['name'] + '.txt' for r in summary['results']})
                for result in summary['results']:
                    data = archive.read(result['name'] + '.txt')
                    self.assertEqual(len(data.splitlines()), summary['frames_per_case'])
                    self.assertEqual(hashlib.sha256(data).hexdigest(), result['input_sha256'])
                    count += 1
        self.assertEqual(count, 1368)

    def test_targeted_trial_inputs_match_summary(self):
        folder = BOSS / 'targeted-30120'
        rows = json.loads((folder / 'summary.json').read_text())
        self.assertEqual(len(rows), 16)
        for row in rows:
            data = (folder / (row['name'] + '.txt')).read_bytes()
            self.assertEqual(len(data.splitlines()), 600)
            self.assertEqual(hashlib.sha256(data).hexdigest(), row['input_sha256'])


if __name__ == '__main__':
    unittest.main()
