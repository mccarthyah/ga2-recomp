import hashlib
import json
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PREV = ROOT / 'playtest-checkpoints/quartet/cave-crossing'
BOULDER = ROOT / 'playtest-checkpoints/quartet/cave-boulder'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class CaveBoulderTests(unittest.TestCase):
    def test_boot_and_trace(self):
        prefix = (PREV / 'boot-to-43320.txt').read_bytes()
        segments = b''.join(p.read_bytes() for p in sorted((BOULDER / 'segments').glob('*.txt')))
        boot = (BOULDER / 'boot-to-44820.txt').read_bytes()
        self.assertEqual(boot, prefix + segments)
        self.assertEqual(len(boot.splitlines()), 44820)
        self.assertEqual(sha(boot), 'e338472b5edd7c14ce9812ccfc719ccd8c6336006d91abd771a8e17ff39654f8')
        for frame, row in enumerate(boot.splitlines(), 1):
            pads = tuple(map(int, row.split(b',')))
            self.assertEqual(len(pads), 4)
            self.assertFalse(pads[0] & 6144, f'lock at {frame}')
            if frame >= 3201:
                self.assertFalse(any(pad & 256 for pad in pads), f'late Start at {frame}')
        state = (BOULDER / 'checkpoints/44820.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 44820)
        self.assertEqual(sha(state), 'cccd411c1db4ecac52cfd35100f27d631ca430bcb13fcf5eecbf4fd116cd8594')
        trace = BOULDER / 'traces/cave44820'
        damage = (trace / 'player-damage-bytes.bin').read_bytes()
        counters = (trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 44820 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(sha(damage), '8589a341134ad994a36fd9b78151e0c45915f29c11c3ab7dc135118828f60da8')
        self.assertTrue(all(x > 0 for x in damage[3200 * 4:]))
        self.assertTrue(all(x == 2 for x in counters[3200 * 4:]))
        audit = json.loads((ROOT / 'playtest-reports/quartet-cave-boulder-44820-audit.json').read_text())
        self.assertEqual(audit['final_state_sha256'], sha(state))
        self.assertEqual(audit['missing_player_slot_counts'], {'()': 41620})
        self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))

    def test_matrix_inputs(self):
        folders = list((BOULDER / 'matrices').iterdir())
        self.assertEqual(len(folders), 6)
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
