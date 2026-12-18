import hashlib
import json
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PREV = ROOT / 'playtest-checkpoints/quartet/cave-boulder'
EXIT = ROOT / 'playtest-checkpoints/quartet/cave-boulder-exit'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class CaveBoulderExitTests(unittest.TestCase):
    def test_boot_and_trace(self):
        boot = (EXIT / 'boot-to-46420.txt').read_bytes()
        self.assertEqual(boot, (PREV / 'boot-to-44820.txt').read_bytes() +
                         (EXIT / 'segments/86-44820-46420.txt').read_bytes())
        self.assertEqual(len(boot.splitlines()), 46420)
        self.assertEqual(sha(boot), 'ed5bbe06e10d7c309d2d1cd2585390ff2564d3b3af9a102a6061f495c289ded9')
        for frame, row in enumerate(boot.splitlines(), 1):
            pads = tuple(map(int, row.split(b',')))
            self.assertEqual(len(pads), 4)
            self.assertFalse(pads[0] & 6144, f'lock at {frame}')
            if frame >= 3201:
                self.assertFalse(any(pad & 256 for pad in pads), f'late Start at {frame}')
        state = (EXIT / 'checkpoints/46420.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 46420)
        self.assertEqual(sha(state), '13b6669fe7329af5186e3c016c40082f1bcc002efc5fa209e48b1fca6daf0f84')
        trace = EXIT / 'traces/cave46420'
        damage = (trace / 'player-damage-bytes.bin').read_bytes()
        counters = (trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 46420 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(sha(damage), 'c3ea3d0db0e4e4c06c1a82c6885c33c9ae4a10c8c2741bcdfb7b3fb505542a51')
        self.assertTrue(all(x > 0 for x in damage[3200 * 4:]))
        self.assertTrue(all(x == 2 for x in counters[3200 * 4:]))
        audit = json.loads((ROOT / 'playtest-reports/quartet-cave-boulder-exit-46420-audit.json').read_text())
        self.assertEqual(audit['final_state_sha256'], sha(state))
        self.assertEqual(audit['missing_player_slot_counts'], {'()': 43220})
        self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))

    def test_matrix_inputs(self):
        folder = EXIT / 'matrices/cave46420-500'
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
