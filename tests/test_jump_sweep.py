"""Tests for reproducible matrix inputs, not game-physics verdicts."""
import argparse
import hashlib
import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
spec = importlib.util.spec_from_file_location('jump_sweep', ROOT / 'tools/jump_sweep.py')
jump = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jump)
import materialize_jump_replay as restore


class JumpSweepTests(unittest.TestCase):
    def test_stern_baseline_is_the_preserved_final_jump(self):
        cases = list(jump.case_specs(jump.SCENARIOS['stern-interior'], [0, 5], ['right'], [3, 7]))
        self.assertEqual(len(cases), 5)
        baseline = next(x for x in cases if x['id'] == 'right-a05-j07')
        self.assertEqual(baseline['segments'], [[5, 64], [7, 66], [85, 64], [65, 0]])
        self.assertEqual(sum(x[0] for x in baseline['segments']), 162)
        control = next(x for x in cases if x['id'] == 'right-control')
        self.assertEqual(control['segments'], [[5, 64], [7, 64], [85, 64], [65, 0]])

    def test_masks_preserve_locks_and_draw_only_last_frame(self):
        self.assertEqual(list(jump.words([[2, 64], [1, 66]], 6144)), [(7232,0,0,0), (7232,0,0,0), (6210,0,0,0)])
        self.assertEqual(list(jump.words([[1, 0], [1, 2]], 0)), [(1024,0,0,0), (2,0,0,0)])
        self.assertEqual(list(jump.words([[1, 66]], 6144, 3)), [(6144,0,66,0)])
        self.assertEqual(list(jump.words([[1, 66]], 6144, 3, (4,))), [(6144,0,66,66)])
        with self.assertRaises(ValueError): list(jump.words([[1, 66]], 6144, 3, (3,)))

    def test_matrix_has_unique_cases(self):
        cases = list(jump.case_specs(jump.SCENARIOS['trix-forest'], [0, 3, 5, 7, 10, 13, 16, 20],
                                    list(jump.DIRECTIONS), [3, 7, 11]))
        self.assertEqual(len(cases), 75)
        self.assertEqual(len({case['id'] for case in cases}), 75)
        self.assertTrue(all(length > 0 for case in cases for length, _ in case['segments']))

    def test_invalid_lists_and_checkpoint_are_rejected(self):
        for value in ('-1', '5,5', 'a', '91'):
            with self.assertRaises(argparse.ArgumentTypeError):
                jump.unique_ints(value, 0, 90)
        with self.assertRaises(ValueError):
            jump.checkpoint_frame(ROOT / 'ga2-settings.bin.txt')

    def test_recorded_stream_can_be_reconstructed_and_checked(self):
        expected = b"7168,0,64,64\n6144,0,66,66\n"
        matrix = {'practice_locks': 'on',
                  'description': {'physical_pad': 3, 'mirror_pads': [4]},
                  'results': [{'id': 'test', 'segments': [[1,64],[1,66]], 'status': 'completed',
                               'completed_frames': 2, 'inputs_sha256': hashlib.sha256(expected).hexdigest()}]}
        self.assertEqual(restore.materialize(matrix, 'test'), expected)
        matrix['results'][0]['segments'][1][1] = 67
        with self.assertRaises(ValueError): restore.materialize(matrix, 'test')

    def test_signed_coordinate_conversion(self):
        self.assertEqual(jump.signed16(65535), -1)
        self.assertEqual(jump.signed16(628), 628)


if __name__ == '__main__':
    unittest.main()
