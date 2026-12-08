import hashlib
import json
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PREV = ROOT / 'playtest-checkpoints/quartet/cave-boulder-exit'
ICE = ROOT / 'playtest-checkpoints/quartet/ice-wave'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class IceWaveTests(unittest.TestCase):
    def test_boot_and_trace(self):
        prefix = (PREV / 'boot-to-46420.txt').read_bytes()
        paths = sorted((ICE / 'segments').glob('[0-9]*.txt'), key=lambda p: int(p.name.split('-')[0]))
        segments = b''.join(p.read_bytes() for p in paths)
        boot = (ICE / 'boot-to-51020.txt').read_bytes()
        self.assertEqual(boot, prefix + segments)
        self.assertEqual(len(boot.splitlines()), 51020)
        self.assertEqual(sha(boot), 'c44d6b38dcea95fd8df99bb956d9238093d817235460510db0d5b0fc2169fde1')
        for frame, row in enumerate(boot.splitlines(), 1):
            pads = tuple(map(int, row.split(b',')))
            self.assertEqual(len(pads), 4)
            self.assertFalse(pads[0] & 6144, f'lock at {frame}')
            if frame >= 3201:
                self.assertFalse(any(pad & 256 for pad in pads), f'late Start at {frame}')
        state = (ICE / 'checkpoints/51020.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 51020)
        self.assertEqual(sha(state), '15de90c0095a166c9c876d513c94ca2048c28ef337de7d55d4337cece00fc834')
        trace = ICE / 'traces/ice51020-alt'
        damage = (trace / 'player-damage-bytes.bin').read_bytes()
        counters = (trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 51020 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(sha(damage), 'd1009280d7a457f893b302a69b4e6fd1ddfa7c2bf65321172ed3b758c738cf2c')
        self.assertTrue(all(x > 0 for x in damage[3200 * 4:]))
        self.assertTrue(all(x == 2 for x in counters[3200 * 4:]))
        audit = json.loads((ROOT / 'playtest-reports/quartet-ice-wave-51020-audit.json').read_text())
        self.assertEqual(audit['final_state_sha256'], sha(state))
        self.assertEqual(audit['missing_player_slot_counts'], {'()': 47820})
        self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))

    def test_matrix_inputs(self):
        folders = list((ICE / 'matrices').iterdir())
        self.assertEqual(len(folders), 20)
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
