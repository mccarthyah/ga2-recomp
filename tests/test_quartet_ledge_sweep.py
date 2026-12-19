import argparse
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from quartet_ledge_sweep import build_sequence, parse_values


class QuartetLedgeSweepTests(unittest.TestCase):
    def test_default_script_matches_existing_rightward_trial(self):
        expected = [32] * 16 + [64] * 2 + [0] * 2 + [80] * 20
        expected += [82] * 7 + [80] * 110
        expected += [0] * (320 - len(expected))
        self.assertEqual(build_sequence(16, 20, 80, True), expected)

    def test_down_left_pair_differs_only_in_jump_bits(self):
        control = build_sequence(48, 30, 160, False, vertical=16, face=128)
        jump = build_sequence(48, 30, 160, True, vertical=16, face=128)
        self.assertEqual(len(jump), 320)
        self.assertEqual(jump[:48], [16] * 48)
        self.assertEqual(jump[48:50], [128, 128])
        self.assertEqual(sum(a != b for a, b in zip(control, jump)), 7)
        self.assertTrue(all((a ^ b) in (0, 2) for a, b in zip(control, jump)))
        self.assertTrue(all(not (word & (256 | 512 | 6144)) for word in jump))

    def test_validation_rejects_duplicate_unsupported_and_overlong(self):
        self.assertEqual(parse_values('0,16,48', 0, 100), [0, 16, 48])
        for value in ('1,1', '', '-1', '101', 'x'):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                parse_values(value, 0, 100)
        with self.assertRaises(argparse.ArgumentTypeError):
            parse_values('64,65', 64, 160, {64, 80, 96, 128, 144, 160})
        with self.assertRaises(ValueError):
            build_sequence(100, 100, 128, True, vertical=16, face=128)


if __name__ == '__main__':
    unittest.main()
