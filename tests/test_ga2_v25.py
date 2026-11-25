import unittest

from tools import ga2_v25 as v25


class V25Tests(unittest.TestCase):
    def test_address_line_routing(self):
        raw = bytearray(0x10000)
        raw[1 << 15] = 0x5a
        data = v25.unscramble(raw)
        self.assertEqual(data[1 << 14], 0x5a)
        self.assertEqual(data.count(b'\x5a'), 1)
        with self.assertRaises(ValueError):
            v25.unscramble(raw[:-1])

    def test_reset_copy_and_capture_lanes(self):
        data = bytearray(0x10000)
        data[0xfff0:0xfff5] = bytes.fromhex('02 00 04 00 00')
        data[0x400:0x40c] = bytes.fromhex('1f 9d 00 10 f2 d0 7f 00 08 35 18 00')
        data[0x504:0x51d] = bytes.fromhex(
            '44 36 1d 05 4c 80 00 d8 30 00 83 14 9e 4e 15 8a c6 01 8a c7 01 2c 38 f2 c3')
        expected = bytes(range(48))
        data[0x51d:0x54d] = expected
        program = bytes(v25.WAKE_TABLE) + expected
        capture = bytearray(b'\xff' * 96)
        capture[::2] = expected
        report = v25.inspect(program, data, capture)
        self.assertEqual(report['entry_pc'], 0x400)
        self.assertEqual(report['bootstrap']['first_call_target'], 0x424)
        self.assertEqual(report['bootstrap']['stack_segment'], 0x1000)
        self.assertEqual(report['bootstrap']['stack_pointer_before_call'], 0x800)
        self.assertEqual(report['v25_wake_es_offset'], 0x80)
        self.assertEqual(report['capture_mismatch_bus_addresses'], [])
        capture[1:3] = b'\x00\xff'
        self.assertEqual(v25.inspect(program, data, capture)['capture_mismatch_bus_addresses'],
                         [0xa00101, 0xa00102])
        data[0x51b] = 0
        with self.assertRaisesRegex(ValueError, 'unrecognized'):
            v25.inspect(program, data)
