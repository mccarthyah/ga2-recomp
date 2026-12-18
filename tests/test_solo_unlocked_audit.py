import hashlib
from pathlib import Path
import tempfile
import unittest

from tools.audit_solo_unlocked import DEFAULT, program_for_cwd, read_inputs


class UnlockedSoloInputTests(unittest.TestCase):
    def test_program_image_is_taken_from_runtime_working_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            cwd = Path(directory) / 'isolated'
            (cwd / 'build').mkdir(parents=True)
            with self.assertRaises(FileNotFoundError):
                program_for_cwd(cwd)
            program = cwd / 'build/program.bin'
            program.write_bytes(b'program')
            self.assertEqual(program_for_cwd(cwd), program)

    def test_archived_input_and_checkpoint(self):
        inputs = DEFAULT / 'inputs.txt'
        words = read_inputs(inputs)
        self.assertEqual(len(words), 6000)
        self.assertEqual(hashlib.sha256(inputs.read_bytes()).hexdigest(),
                         '9910b4755bd1badb0a3001dca1a82748f426ec52722c4fd243db4becb6b23b2a')
        self.assertEqual(hashlib.sha256((DEFAULT / 'frame-6000.state').read_bytes()).hexdigest(),
                         '999b3e04297d79b68857d80b59a38bf303b0b30bfd85544f620229e14f9669ec')
        self.assertTrue(all(x & 512 for x in words[3609:3617]))
        self.assertTrue(all(x & 256 for x in words[3633:3641]))

    def test_boot_to_post_cart_checkpoint_and_input_prefix(self):
        inputs = DEFAULT / 'inputs-to-50248.txt'
        words = read_inputs(inputs)
        self.assertEqual(len(words), 50248)
        self.assertEqual(words[:6000], read_inputs(DEFAULT / 'inputs.txt'))
        self.assertEqual(hashlib.sha256(inputs.read_bytes()).hexdigest(),
                         '6c4afcf69be01c44441d1a70e9dd613bf4f0902dd8270ff08f964fc3a5cd934e')
        self.assertEqual(hashlib.sha256((DEFAULT / 'frame-50248.state').read_bytes()).hexdigest(),
                         '77caef9691fb193c3b2317ca28fa440ce13a7a6e1728b7fb83fde7a3ee69f6fb')

    def test_rejects_locked_or_malformed_frames(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'input.txt'
            for data in (b'4096\n', b'2048\n', b'32768\n', b'5,0\n', b'1', b'', b'-1\n'):
                path.write_bytes(data)
                with self.subTest(data=data), self.assertRaises(ValueError):
                    read_inputs(path)


if __name__ == '__main__':
    unittest.main()
