import hashlib
from pathlib import Path
import tempfile
import unittest
import zipfile
import zlib

from tools import ga2_rom as rom


class RomTests(unittest.TestCase):
    def test_assembly_mirrors_and_lane_order(self):
        chips = {'linear': b'ab', 'even': b'cd', 'odd': b'EF', 'word': b'ghij'}
        specs = {
            'linear': dict(region='v60', offset=0, group=1, stride=1, repeats=2),
            'even': dict(region='v60', offset=4, group=1, stride=2, repeats=2),
            'odd': dict(region='v60', offset=5, group=1, stride=2, repeats=2),
            'word': dict(region='sprites', offset=2, group=2, stride=8, repeats=1),
        }
        images = rom.assemble(chips, specs, {'v60': 12, 'sprites': 16})
        self.assertEqual(images['v60'], b'ababcEdFcEdF')
        self.assertEqual(images['sprites'], bytes.fromhex('00006768000000000000696a00000000'))

    def test_archive_checks_and_duplicate_detection(self):
        name, data = 'test.ic', b'abc'
        specs = {name: dict(size=len(data), crc32=f'{zlib.crc32(data):08x}',
                            sha1=hashlib.sha1(data).hexdigest())}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'test.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                archive.writestr('nested/' + name, data)
            self.assertEqual(rom.read_chips(path, specs), {name: data})
            for digest in ('crc32', 'sha1'):
                wrong = {name: {**specs[name], digest: '0'}}
                with self.subTest(digest=digest), self.assertRaisesRegex(ValueError, 'CRC32 or SHA-1'):
                    rom.read_chips(path, wrong)
            with zipfile.ZipFile(path, 'a') as archive:
                archive.writestr(name, data)
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                rom.read_chips(path, specs)

    def test_reset_is_an_instruction_not_a_pointer(self):
        program = bytearray(0x200000)
        program[0xffff0:0xffff6] = bytes.fromhex('d6 f3 06 05 10 00')
        info = rom.reset_info(program)
        self.assertEqual(info['bus_pc'], 0xfffff0)
        self.assertEqual(info['rom_offset'], 0x0ffff0)
        self.assertEqual(info['entry_pc'], 0x100506)
        program[0xffff0] = 0
        with self.assertRaisesRegex(ValueError, 'expected a V60 JMP'):
            rom.reset_info(program)
