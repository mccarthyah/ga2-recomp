import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import zipfile

from tools import recompile as rc


class RecompileTests(unittest.TestCase):
    def test_layout_and_hash_validation(self):
        names = list(rc.CHIPS)
        chips = [b'a' * 0x20000, b'b' * 0x20000,
                 b'c' * 0x40000, b'd' * 0x40000]
        manifest = {name: (len(data), hashlib.sha1(data).hexdigest())
                    for name, data in zip(names, chips)}
        with tempfile.TemporaryDirectory() as directory, patch.object(rc, 'CHIPS', manifest):
            path = Path(directory) / 'test.zip'
            with zipfile.ZipFile(path, 'w') as archive:
                for name, data in zip(names, chips):
                    archive.writestr(name, data)
            rom = rc.load_program(path)
            self.assertEqual(rom, b'a' * 0x80000 + b'b' * 0x80000 + b'cd' * 0x80000)
            manifest[names[0]] = (len(chips[0]), '0' * 40)
            with self.assertRaisesRegex(ValueError, 'wrong SHA-1'):
                rc.load_program(path)

    def test_reset_mirror_and_jump(self):
        rom = bytearray(0x200000)
        rom[0xffff0:0xffff6] = bytes.fromhex('d6 f3 00 01 10 00')
        rom[0x100100:0x100104] = bytes.fromhex('2d 21 e8 ff')
        self.assertEqual(rc.lift_instruction(rom, rc.RESET)[0], 0x100100)
        source = rc.emit(rom)
        self.assertIn('s.r[1] = 0x8u;', source)
        self.assertIn('s.pc = 0x100103u;', source)
        self.assertIn('return "opcode 0xff";', source)

    def test_signed_pc_relative_address(self):
        rom = bytearray(0x20)
        rom[0x10:0x17] = bytes.fromhex('40 2a f2 fc ff ff ff')
        self.assertEqual(rc.lift_instruction(rom, 0x10), (0x17, 's.r[10] = 0xcu;'))

    def test_cycle_is_not_unrolled(self):
        rom = bytearray(0x100000)
        rom[0xffff0:0xffff6] = bytes.fromhex('d6 f3 f0 ff ff 00')
        source = rc.emit(rom)
        self.assertEqual(source.count('++s.executed;'), 1)
        self.assertIn('instruction budget exhausted', source)
        self.assertEqual(source.count('goto pc_fffff0;'), 2)

    def test_call_return_dispatch(self):
        rom = bytearray(0x200000)
        rom[0xffff0:0xffff6] = bytes.fromhex('48 f0 ff ff 00 00')
        rom[0xfffe0] = 0xca
        source = rc.emit(rom)
        self.assertIn('s.push32(0xfffff3u);', source)
        self.assertIn('goto pc_ffffe0;', source)
        self.assertIn('case 0xfffff3u: goto pc_fffff3;', source)
        self.assertIn('untranslated return target', source)

    def test_retis_continuation_and_immediate_width(self):
        rom = bytearray(0x200000)
        rom[0xffff0:0xffff8] = bytes.fromhex('fa e0 2d 20 f4 00 00 01')
        rom[0xffff8:0xffffa] = bytes.fromhex('00 ff')
        source = rc.emit(rom, {rc.RESET: 0xfffff2})
        self.assertIn('s.return_from_exception(0);', source)
        self.assertIn('case 0xfffff2u: goto pc_fffff2;', source)
        self.assertIn('s.r[0] = 0x10000u;', source)
        self.assertIn('goto pc_fffff9;', source)

    def test_dbr_emits_both_edges(self):
        rom = bytearray(0x200000)
        rom[0xffff0:0xffffb] = bytes.fromhex('09 e0 8a 8b c6 a1 fc ff fa 00 00')
        source = rc.emit(rom)
        self.assertIn('s.copy_postincrement(10, 11);', source)
        self.assertIn('if (--s.r[1] != 0) goto pc_fffff0;', source)
        self.assertIn('goto pc_fffff8;', source)
        self.assertEqual(source.count('pc_fffff0:'), 1)


if __name__ == '__main__':
    unittest.main()
