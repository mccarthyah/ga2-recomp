import argparse
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from sample_solo_segment import parse_frames


class SoloSegmentSampleTests(unittest.TestCase):
    def test_frames(self):
        self.assertEqual(parse_frames('6832,6833,6833'), {6832, 6833})
        for invalid in ('', '0', '-1,2', '1,x'):
            with self.subTest(invalid=invalid), self.assertRaises(argparse.ArgumentTypeError):
                parse_frames(invalid)


if __name__ == '__main__':
    unittest.main()
