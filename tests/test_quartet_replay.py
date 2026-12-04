import hashlib
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
QUARTET = ROOT / 'playtest-checkpoints/quartet'


class QuartetReplayTests(unittest.TestCase):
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
