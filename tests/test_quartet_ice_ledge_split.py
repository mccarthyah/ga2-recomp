import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from quartet_shadow_trace import intervals
from quartet_split_sweep import pad_words

PREV = ROOT / 'playtest-checkpoints/quartet/ice-ledge'
SPLIT = ROOT / 'playtest-checkpoints/quartet/ice-ledge-split'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class LedgeSplitTests(unittest.TestCase):
    def test_split_words_and_interval_boundaries(self):
        self.assertEqual(pad_words(0, 96, 64, 24, 5, 3), (1123, 96, 64, 96))
        self.assertEqual(pad_words(0, 96, 64, 24, 0, 2, True), (98, 98, 66, 98))
        for frame in range(80):
            pads = pad_words(frame, 80, 128, 40, 5, 3)
            self.assertFalse(pads[0] & 6144)
            self.assertFalse(any(word & 256 for word in pads))
        with self.assertRaises(ValueError):
            pad_words(0, 96, 64, 0, 0, 3)
        self.assertEqual(intervals([1, 401, 402, 2, 403], 2, lambda x: x > 400), [[2, 3], [5, 5]])
        self.assertEqual(intervals([401, 402, 1], 2, lambda x: x > 400), [[2, 2]])

    def test_boot_and_candidate_shadow_traces(self):
        old = (PREV / 'boot-to-52020.txt').read_bytes()
        removed = (PREV / 'segments/105-51720-52020.txt').read_bytes()
        self.assertTrue(old.endswith(removed))
        paths = sorted((SPLIT / 'segments').glob('[0-9]*.txt'))
        boot = (SPLIT / 'boot-to-52520.txt').read_bytes()
        self.assertEqual(boot, old[:-len(removed)] + b''.join(p.read_bytes() for p in paths))
        self.assertEqual(len(boot.splitlines()), 52520)
        self.assertEqual(sha(boot), 'f81a0660be2d6ed8fa624d691e5dcac3e2977a7c9e3cfae9d03f6e487d75242f')
        for frame, row in enumerate(boot.splitlines(), 1):
            pads = tuple(map(int, row.split(b',')))
            self.assertEqual(len(pads), 4)
            self.assertFalse(pads[0] & 6144, f'lock at {frame}')
            if frame >= 3201:
                self.assertFalse(any(pad & 256 for pad in pads), f'late Start at {frame}')
        state = (SPLIT / 'checkpoints/52520.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 52520)
        self.assertEqual(sha(state), '83718ee4fb0b7b043ff0c500e412f3dca134a16b7b18dbb8e0080135afa9146e')
        trace = SPLIT / 'traces/ledge52520-split'
        damage = (trace / 'player-damage-bytes.bin').read_bytes()
        counters = (trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 52520 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(sha(damage), '44e04e2d597819b9487f316442209682350d3996893b33c90fd8b0f8cfe71c61')
        self.assertTrue(all(x > 0 for x in damage[3200 * 4:]))
        self.assertTrue(all(x == 2 for x in counters[3200 * 4:]))
        shadow = (SPLIT / 'traces/ledge52520-shadow/shadow-y-u16le.bin').read_bytes()
        self.assertEqual(len(shadow), 52520 * 4 * 2)
        self.assertEqual(sha(shadow), '7be7bd010d126e5587fb06ff5db865640bc5221091115dad775604b3d9931fee')
        values = list(struct.iter_unpack('<4H', shadow))
        self.assertEqual([max(row[p] for row in values[3200:]) for p in range(4)], [243, 243, 245, 244])
        audit = json.loads((ROOT / 'playtest-reports/quartet-ice-ledge-split-52520-audit.json').read_text())
        self.assertEqual(audit['final_state_sha256'], sha(state))
        self.assertEqual(audit['missing_player_slot_counts'], {'()': 49320})
        self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))

    def test_archived_inputs(self):
        folders = list((SPLIT / 'matrices').iterdir())
        self.assertEqual(len(folders), 17)
        for folder in folders:
            summary = json.loads((folder / 'summary.json').read_text())
            with zipfile.ZipFile(folder / 'inputs.zip') as archive:
                self.assertEqual(set(archive.namelist()), {r['name'] + '.txt' for r in summary['results']})
                for row in summary['results']:
                    data = archive.read(row['name'] + '.txt')
                    self.assertEqual(len(data.splitlines()), summary['frames_per_case'])
                    self.assertEqual(sha(data), row['input_sha256'])
        jump = SPLIT / 'jump-solo'
        matrix = json.loads((jump / 'matrix.json').read_text())
        self.assertEqual(len(matrix['results']), 75)
        with zipfile.ZipFile(jump / 'inputs.zip') as archive:
            for row in matrix['results']:
                self.assertEqual(sha(archive.read(row['id'] + '.txt')), row['inputs_sha256'])


if __name__ == '__main__':
    unittest.main()
