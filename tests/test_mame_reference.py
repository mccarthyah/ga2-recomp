import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from mame_reference import checked_inputs


class ReferenceInputTests(unittest.TestCase):
    def check(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'inputs.txt'
            path.write_text(content, encoding='ascii')
            return checked_inputs(path)

    def test_valid_four_pad_arcade_controls(self):
        self.assertEqual(self.check('0,0,0,0\n768,64,2,4\n'), 2)

    def test_rejects_native_practice_render_and_service_flags(self):
        for value in (8, 1024, 2048, 4096, 8192, 16384):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.check(f'{value},0,0,0\n')

    def test_rejects_incomplete_or_invalid_words(self):
        for content in ('', '0\n', '0,0,0,0,0\n', '1,-1,0,0\n', '1,0,0,nope\n'):
            with self.subTest(content=content), self.assertRaises(ValueError):
                self.check(content)

    def test_checked_in_jump_and_control_differ_only_in_jump_window(self):
        root = Path(__file__).resolve().parents[1] / 'playtest-checkpoints/reference/mame2003-plus'
        jump = root / 'scene1-jump-inputs.txt'
        control = root / 'scene1-control-inputs.txt'
        self.assertEqual(checked_inputs(jump), 4060)
        self.assertEqual(checked_inputs(control), 4060)
        j = jump.read_text().splitlines()
        c = control.read_text().splitlines()
        self.assertEqual([i + 1 for i, (a, b) in enumerate(zip(j, c)) if a != b], list(range(4001, 4008)))
        self.assertTrue(all(j[i - 1] == '2,0,0,0' and c[i - 1] == '0,0,0,0' for i in range(4001, 4008)))


if __name__ == '__main__':
    unittest.main()
