"""The stress probes are deterministic, but do not assert gameplay outcomes."""
import hashlib
import unittest

from tools.stress_checkpoint_inputs import input_stream


class CheckpointStressTests(unittest.TestCase):
    def test_recorded_solo_streams_are_reproducible(self):
        for seed, expected in ((17, '0a07abe5c4f876f1ffb57e8e7841161e0cdbd96d8c36313b1bfd24bd0ea64ed5'),
                               (5, 'f519ec7ea42403cc614493f516fa8a5d241793ca2b5de1f800b230c75fba0425')):
            data = input_stream(seed, 4000, 1)
            self.assertEqual(hashlib.sha256(data).hexdigest(), expected)
            self.assertEqual(len(data.splitlines()), 4000)

    def test_four_players_have_independent_legal_masks_and_optional_locks(self):
        data = input_stream(23, 4000, 4)
        self.assertEqual(data, input_stream(23, 4000, 4))
        lines = [tuple(map(int, line.split(b','))) for line in data.splitlines()]
        self.assertTrue(all(len(p) == 4 and p[0] & 7168 == 7168 and all(0 <= x <= 511 for x in p[1:]) for p in lines))
        self.assertTrue(any(p[1] != p[2] for p in lines))
        unlocked = input_stream(23, 5, 4, False)
        self.assertTrue(all(int(line.split(b',')[0]) & 7168 == 1024 for line in unlocked.splitlines()))

    def test_bad_arguments(self):
        for frames, players in ((0, 1), (5, 2), (-1, 4)):
            with self.assertRaises(ValueError):
                input_stream(1, frames, players)


if __name__ == '__main__':
    unittest.main()
