import hashlib
import json
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PREV = ROOT / 'playtest-checkpoints/quartet/cave-wave-followup'
CROSS = ROOT / 'playtest-checkpoints/quartet/cave-crossing'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class CaveCrossingTests(unittest.TestCase):
    def test_boot_route_and_trace(self):
        old = (PREV / 'boot-to-39520.txt').read_bytes()
        removed = (PREV / 'segments/63-39420-39520.txt').read_bytes()
        self.assertTrue(old.endswith(removed))
        segments = b''.join(p.read_bytes() for p in sorted((CROSS / 'segments').glob('[0-9]*.txt')))
        boot = (CROSS / 'boot-to-43320.txt').read_bytes()
        self.assertEqual(boot, old[:-len(removed)] + segments)
        self.assertEqual(len(boot.splitlines()), 43320)
        self.assertEqual(sha(boot), '1ee6747b4d89f1defbe64af11ac60c231368974936d37bff1942b8743f061a7e')
        for frame, row in enumerate(boot.splitlines(), 1):
            pads = tuple(map(int, row.split(b',')))
            self.assertEqual(len(pads), 4)
            self.assertFalse(pads[0] & 6144, f'lock at {frame}')
            if frame >= 3201:
                self.assertFalse(any(pad & 256 for pad in pads), f'late Start at {frame}')
        state = (CROSS / 'checkpoints/43320.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 43320)
        self.assertEqual(sha(state), '72d641ee6b97a4757b0c076d6ef0d641c3fe1d8b8c88f5c2e099bda230789168')
        trace = CROSS / 'traces/cave43320'
        damage = (trace / 'player-damage-bytes.bin').read_bytes()
        counters = (trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 43320 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(sha(damage), '70b11939f7970300d00fddd646befa9c84fad29207a91afeedddb9f9811a34fb')
        self.assertTrue(all(x > 0 for x in damage[3200 * 4:]))
        self.assertTrue(all(x == 2 for x in counters[3200 * 4:]))
        audit = json.loads((ROOT / 'playtest-reports/quartet-cave-crossing-43320-audit.json').read_text())
        self.assertEqual(audit['final_state_sha256'], sha(state))
        self.assertEqual(audit['missing_player_slot_counts'], {'()': 40120})
        self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))

    def test_exact_matrix_inputs(self):
        folders = list((CROSS / 'matrices').iterdir())
        self.assertEqual(len(folders), 19)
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
