import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from trace_solo_player_fields import summarize


class SoloPlayerFieldTests(unittest.TestCase):
    def test_post_frame_numbering_and_transitions(self):
        fields = summarize(bytes([1, 1, 1, 2, 3, 2]), 6000)
        self.assertEqual(fields[0]['transitions'], [[6001, 1], [6003, 3]])
        self.assertEqual(fields[1]['transitions'], [[6001, 1], [6002, 2]])
        self.assertEqual(fields[0]['counts'], {1: 2, 3: 1})

    def test_rejects_partial_frame(self):
        with self.assertRaises(ValueError):
            summarize(b'\x01', 0)


if __name__ == '__main__':
    unittest.main()
