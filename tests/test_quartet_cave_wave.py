import hashlib
import json
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CAVE = ROOT / 'playtest-checkpoints/quartet/cave-route'
WAVE = ROOT / 'playtest-checkpoints/quartet/cave-wave'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class CaveWaveTests(unittest.TestCase):
    def test_boot_and_trace(self):
        prefix = (CAVE / 'boot-to-35520.txt').read_bytes()
        segments = b''.join(p.read_bytes() for p in sorted((WAVE / 'segments').glob('[0-9]*.txt')))
        boot = (WAVE / 'boot-to-39320.txt').read_bytes()
        self.assertEqual(boot, prefix + segments)
        self.assertEqual(len(boot.splitlines()), 39320)
        self.assertEqual(sha(boot), 'fcc18fb3ac5cf85183aed0d3b679db05de2d6356014d0f4437fe1b458227013c')
        for frame, row in enumerate(boot.splitlines(), 1):
            pads = tuple(map(int, row.split(b',')))
            self.assertEqual(len(pads), 4)
            self.assertFalse(pads[0] & 6144, f'lock at {frame}')
            if frame >= 3201:
                self.assertFalse(any(pad & 256 for pad in pads), f'late Start at {frame}')
        state = (WAVE / 'checkpoints/39320.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 39320)
        self.assertEqual(sha(state), '4d86fe7e1e8574d404f41f5ea6f8189025e6986a3aeb7481d81a1ccbdd5b9df0')
        trace = WAVE / 'traces/cave39320'
        damage = (trace / 'player-damage-bytes.bin').read_bytes()
        counters = (trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 39320 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(sha(damage), 'd783480c5d3d49bfe09b2d282b2940db132033b6219b697d40c0e85e5181dfba')
        self.assertTrue(all(x > 0 for x in damage[3200 * 4:]))
        self.assertTrue(all(x == 2 for x in counters[3200 * 4:]))
        self.assertEqual(list(damage[-4:]), [2, 2, 2, 2])
        audit = json.loads((ROOT / 'playtest-reports/quartet-cave-wave-39320-audit.json').read_text())
        self.assertEqual(audit['final_state_sha256'], sha(state))
        self.assertEqual(audit['missing_player_slot_counts'], {'()': 36120})
        self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))

    def test_all_exploratory_inputs(self):
        folders = list((WAVE / 'matrices').iterdir())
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
