import hashlib
import json
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
WAVE = ROOT / 'playtest-checkpoints/quartet/cave-wave'
FOLLOW = ROOT / 'playtest-checkpoints/quartet/cave-wave-followup'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class CaveWaveFollowupTests(unittest.TestCase):
    def test_boot_replay_and_trace(self):
        old = (WAVE / 'boot-to-39320.txt').read_bytes()
        replaced = (WAVE / 'segments/61-39220-39320.txt').read_bytes()
        self.assertTrue(old.endswith(replaced))
        new_segments = b''.join(p.read_bytes() for p in sorted((FOLLOW / 'segments').glob('[0-9]*.txt')))
        boot = (FOLLOW / 'boot-to-39520.txt').read_bytes()
        self.assertEqual(boot, old[:-len(replaced)] + new_segments)
        self.assertEqual(len(boot.splitlines()), 39520)
        self.assertEqual(sha(boot), 'a34e15056221d161d13db3612786f3cb4e66a4cd03099ef54ea018fc34c2691d')
        for frame, row in enumerate(boot.splitlines(), 1):
            pads = tuple(map(int, row.split(b',')))
            self.assertEqual(len(pads), 4)
            self.assertFalse(pads[0] & 6144, f'lock at {frame}')
            if frame >= 3201:
                self.assertFalse(any(pad & 256 for pad in pads), f'late Start at {frame}')
        state = (FOLLOW / 'checkpoints/39520.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 39520)
        self.assertEqual(sha(state), '5c8757963189c09e56d2c0dcff94f78f7ec9ac13628e9e9e21378213773defea')
        trace = FOLLOW / 'traces/cave39520'
        damage = (trace / 'player-damage-bytes.bin').read_bytes()
        counters = (trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 39520 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(sha(damage), '0bb7a4a3d05b053854a4370f0e7047ec2c1b5c695bab3938f77f28b2353cb2cf')
        self.assertTrue(all(x > 0 for x in damage[3200 * 4:]))
        self.assertTrue(all(x == 2 for x in counters[3200 * 4:]))
        audit = json.loads((ROOT / 'playtest-reports/quartet-cave-wave-followup-39520-audit.json').read_text())
        self.assertEqual(audit['final_state_sha256'], sha(state))
        self.assertEqual(audit['missing_player_slot_counts'], {'()': 36320})
        self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))

    def test_exploratory_matrices(self):
        folders = list((FOLLOW / 'matrices').iterdir())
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
