import hashlib
import json
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
QUARTET = ROOT / 'playtest-checkpoints/quartet'
PRISON = QUARTET / 'prison-search'


class PrisonSearchTests(unittest.TestCase):
    def test_boot_route_and_traces(self):
        prefix = (QUARTET / 'tent-search/boot-to-21720-jump.txt').read_bytes()
        segments = sorted((PRISON / 'segments').glob('*.txt'))
        boot = (PRISON / 'boot-to-26220.txt').read_bytes()
        self.assertEqual(boot, prefix + b''.join(path.read_bytes() for path in segments[:6]))
        later = (PRISON / 'boot-to-27220.txt').read_bytes()
        self.assertEqual(later, boot + b''.join(path.read_bytes() for path in segments[6:]))
        self.assertEqual(len(later.splitlines()), 27220)
        self.assertEqual(hashlib.sha256(later).hexdigest(),
                         'a3968154ddf998bc5f321a873eeee38e190383ac649c0a589ad85e1744c6277d')
        later_state = (PRISON / 'checkpoints/27220.state').read_bytes()
        self.assertEqual(int.from_bytes(later_state[17:21], 'little'), 27220)
        self.assertEqual(hashlib.sha256(later_state).hexdigest(),
                         '6a06085207c67a3f56013391455ad524575a0508a58dccba0d40181237d466cd')
        later_trace = PRISON / 'traces/27220'
        later_damage = (later_trace / 'player-damage-bytes.bin').read_bytes()
        later_counters = (later_trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(later_damage), 27220 * 4)
        self.assertEqual(len(later_counters), len(later_damage))
        self.assertEqual(hashlib.sha256(later_damage).hexdigest(),
                         'be40345ae2b05caaf94dfce21ecc0442d5222657bf3c39a1883ee2a449a73e6a')
        self.assertTrue(all(value > 0 for value in later_damage[3200 * 4:]))
        self.assertTrue(all(value == 2 for value in later_counters[3200 * 4:]))
        self.assertEqual(len(boot.splitlines()), 26220)
        self.assertEqual(hashlib.sha256(boot).hexdigest(),
                         '4ade38e31ebecae5e19c6629632c29bff876259be66f6901147b26a32ae817b9')
        for frame, line in enumerate(boot.splitlines(), 1):
            words = tuple(map(int, line.split(b',')))
            self.assertEqual(len(words), 4)
            self.assertEqual(words[0] & 6144, 0, f'lock at frame {frame}')
            if frame >= 3201:
                self.assertFalse(any(word & 256 for word in words), f'late Start at frame {frame}')
        state = (PRISON / 'checkpoints/26220.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 26220)
        self.assertEqual(hashlib.sha256(state).hexdigest(),
                         '5c9f27112bd796f821d747b824cc1a0837e4ca72319442b78b709b13faa1c913')
        trace = PRISON / 'traces/26220'
        damage = (trace / 'player-damage-bytes.bin').read_bytes()
        counters = (trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 26220 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(hashlib.sha256(damage).hexdigest(),
                         '5b97818f66ecfb3e1d29b6cfce1bcf4b38b4b8ee16b4a77d9d9319243c17019d')
        self.assertTrue(all(value > 0 for value in damage[3200 * 4:]))
        self.assertTrue(all(value == 2 for value in counters[3200 * 4:]))
        self.assertEqual(list(damage[-4:]), [2, 4, 2, 2])

    def test_archived_trial_inputs_match_summaries(self):
        count = 0
        folders = list((PRISON / 'matrices').iterdir())
        self.assertEqual(len(folders), 15)
        for folder in folders:
            summary = json.loads((folder / 'summary.json').read_text())
            with zipfile.ZipFile(folder / 'inputs.zip') as archive:
                self.assertEqual(set(archive.namelist()), {r['name'] + '.txt' for r in summary['results']})
                for result in summary['results']:
                    data = archive.read(result['name'] + '.txt')
                    self.assertEqual(len(data.splitlines()), summary['frames_per_case'])
                    self.assertEqual(hashlib.sha256(data).hexdigest(), result['input_sha256'])
                    count += 1
        self.assertEqual(count, 996)


if __name__ == '__main__':
    unittest.main()
