import hashlib
import json
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PREV = ROOT / 'playtest-checkpoints/quartet/ice-wave'
LEDGE = ROOT / 'playtest-checkpoints/quartet/ice-ledge'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class IceLedgeTests(unittest.TestCase):
    def test_boot_and_trace(self):
        prefix = (PREV / 'boot-to-51020.txt').read_bytes()
        segments = b''.join(p.read_bytes() for p in sorted((LEDGE / 'segments').glob('[0-9]*.txt')))
        boot = (LEDGE / 'boot-to-52020.txt').read_bytes()
        self.assertEqual(boot, prefix + segments)
        self.assertEqual(len(boot.splitlines()), 52020)
        self.assertEqual(sha(boot), '14c3cb4e775eb1f65f6b094b71d1706224f6079444eec5ee838b5defdace8d14')
        for frame, row in enumerate(boot.splitlines(), 1):
            pads = tuple(map(int, row.split(b',')))
            self.assertEqual(len(pads), 4)
            self.assertFalse(pads[0] & 6144, f'lock at {frame}')
            if frame >= 3201:
                self.assertFalse(any(pad & 256 for pad in pads), f'late Start at {frame}')
        state = (LEDGE / 'checkpoints/52020.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 52020)
        self.assertEqual(sha(state), 'fa1dce3252b167af763e3d6ac8617bfc4c6506dd03421cffba1e385cfe5dfc05')
        trace = LEDGE / 'traces/ice52020'
        damage = (trace / 'player-damage-bytes.bin').read_bytes()
        counters = (trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 52020 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(sha(damage), 'e771dacd1119050ffe8c467f03618271348d3d5524ee96aba577b21b7ccf3768')
        self.assertTrue(all(x > 0 for x in damage[3200 * 4:]))
        self.assertTrue(all(x == 2 for x in counters[3200 * 4:]))
        audit = json.loads((ROOT / 'playtest-reports/quartet-ice-ledge-52020-audit.json').read_text())
        self.assertEqual(audit['final_state_sha256'], sha(state))
        self.assertEqual(audit['missing_player_slot_counts'], {'()': 48820})
        self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))

    def test_matrix_inputs(self):
        folders = list((LEDGE / 'matrices').iterdir())
        self.assertEqual(len(folders), 5)
        for folder in folders:
            summary = json.loads((folder / 'summary.json').read_text())
            self.assertEqual(len(summary['results']), 72)
            with zipfile.ZipFile(folder / 'inputs.zip') as archive:
                self.assertEqual(set(archive.namelist()), {r['name'] + '.txt' for r in summary['results']})
                for row in summary['results']:
                    data = archive.read(row['name'] + '.txt')
                    self.assertEqual(len(data.splitlines()), summary['frames_per_case'])
                    self.assertEqual(sha(data), row['input_sha256'])


if __name__ == '__main__':
    unittest.main()
