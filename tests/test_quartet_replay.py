import hashlib
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from audit_quartet_replay import missing_player_slots
QUARTET = ROOT / 'playtest-checkpoints/quartet'


class QuartetReplayTests(unittest.TestCase):
    def test_slot_audit_reports_missing_not_present_slots(self):
        self.assertEqual(missing_player_slots('S 0 | 1:a:0:0:0:0 3:a:0:0:0:0 5:a:0:0:0:0 7:a:0:0:0:0'), ())
        self.assertEqual(missing_player_slots('S 0 | 1:a:0:0:0:0 7:a:0:0:0:0'), (3, 5))
        self.assertEqual(missing_player_slots('S 0 |'), (1, 3, 5, 7))
        with self.assertRaises(ValueError):
            missing_player_slots('S 0')

    def test_continuous_later_checkpoint_and_segments(self):
        settlement_to_ship = (QUARTET / 'settlement-to-ship-inputs.txt').read_bytes()
        far_bank = (QUARTET / 'settlement-to-forest-far-bank-inputs.txt').read_bytes()
        ship_to_postboss = (QUARTET / 'ship-to-postboss-inputs.txt').read_bytes()
        self.assertTrue(settlement_to_ship.startswith(far_bank))
        self.assertEqual(len(settlement_to_ship.splitlines()), 90995)
        self.assertEqual(len(far_bank.splitlines()), 15995)
        self.assertEqual(len(ship_to_postboss.splitlines()), 42720)
        combined = (QUARTET / 'boot-to-settlement-inputs.txt').read_bytes() + settlement_to_ship + ship_to_postboss
        self.assertEqual(hashlib.sha256(combined).hexdigest(),
                         '4c1d70076534fa78fd6297a7aceeceb4245bb2c012303c407c81dc418b69ab43')
        for frame, line in enumerate(combined.splitlines(), 1):
            words = [int(word) for word in line.split(b',')]
            self.assertEqual(len(words), 4, f'frame {frame}')
            self.assertEqual(words[0] & 6144, 6144, f'locks at frame {frame}')
            if frame >= 3201:
                self.assertFalse(any(word & 256 for word in words), f'Start at frame {frame}')
        for filename, frame, sha in [
            ('continuous-forest-far-bank.state', 163355, '82c9737e25b01d92b4ef7beaaa0d6a964725a228078cdc769e82f2f7afd8d51b'),
            ('continuous-courtyard.state', 181355, '1acb7e9ad973d0bf6bf4bc778b4f7f688612ae0d068a62c90201e72d81592743'),
            ('continuous-ship.state', 238355, '49fb5cd42cf29b606dc9f24735ad311dec33c0bc0326772391283eb00235fccc'),
            ('continuous-ship-interior.state', 259355, '5200644f35e71d27104452f4f2bc08af08094b430f0dde0d813feaa544476a78'),
            ('continuous-postboss-approach.state', 281075, '1d680bb5d36b238ff60e26dfaebe3d5415d6b40cf5575fba5b9ccab6065c564f'),
        ]:
            state = (QUARTET / filename).read_bytes()
            self.assertEqual(hashlib.sha256(state).hexdigest(), sha, filename)
            self.assertEqual(state[:17], b'GA2-WORLD-STATE-2', filename)
            self.assertEqual(int.from_bytes(state[17:21], 'little'), frame, filename)

    def test_boot_stream_and_checkpoint_integrity(self):
        replay = (QUARTET / 'boot-to-settlement-inputs.txt').read_bytes()
        self.assertEqual(hashlib.sha256(replay).hexdigest(),
                         'a6d9aa6e7a7c140581cebb0393528ef39fadea6cb829dd7e009b77f660086b32')
        lines = replay.splitlines()
        self.assertEqual(len(lines), 147360)
        for frame, line in enumerate(lines, 1):
            words = [int(word) for word in line.split(b',')]
            self.assertEqual(len(words), 4, f'frame {frame}')
            self.assertEqual(words[0] & 6144, 6144, f'locks at frame {frame}')
            if frame >= 3201:
                self.assertFalse(any(word & 256 for word in words), f'Start at frame {frame}')
        state = (QUARTET / 'continuous-settlement.state').read_bytes()
        self.assertEqual(hashlib.sha256(state).hexdigest(),
                         'afbb8dc18fe30c7bbf924d569eebc809d1e231a2c75b8a605b39861598676e36')
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 147360)


if __name__ == '__main__':
    unittest.main()
