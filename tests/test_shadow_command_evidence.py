"""Integrity checks for the finite, artificially forced shadow-command capture."""
from pathlib import Path
import struct
import unittest
import zlib


EVIDENCE = Path(__file__).resolve().parent.parent / 'playtest-reports/evidence/mame-opening-shadow-command'


def rgb555(path):
    data = path.read_bytes()
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('invalid PNG signature')
    pos, compressed, size = 8, bytearray(), None
    while pos < len(data):
        length = struct.unpack_from('>I', data, pos)[0]
        tag = data[pos + 4:pos + 8]
        payload = data[pos + 8:pos + 8 + length]
        crc = struct.unpack_from('>I', data, pos + 8 + length)[0]
        if zlib.crc32(tag + payload) != crc:
            raise ValueError('bad PNG CRC')
        pos += 12 + length
        if tag == b'IHDR':
            width, height, depth, color, compression, filtering, interlace = struct.unpack('>IIBBBBB', payload)
            if (width, height, depth, color, compression, filtering, interlace) != (320, 224, 8, 2, 0, 0, 0):
                raise ValueError('unexpected PNG format')
            size = (width, height)
        elif tag == b'IDAT':
            compressed.extend(payload)
        elif tag == b'IEND':
            break
    if size is None:
        raise ValueError('missing PNG header')
    raw = zlib.decompress(compressed)
    stride = size[0] * 3 + 1
    if len(raw) != stride * size[1]:
        raise ValueError('bad PNG image length')
    pixels = []
    for y in range(size[1]):
        row = raw[y * stride:(y + 1) * stride]
        if row[0] != 0:
            raise ValueError('unexpected PNG filter')
        pixels.extend(tuple(c >> 3 for c in row[x:x + 3]) for x in range(1, stride, 3))
    return pixels


class ShadowCommandEvidence(unittest.TestCase):
    def test_forced_command_and_reference_phase(self):
        before = rgb555(EVIDENCE / 'native-forced-before-1535.png')
        after = rgb555(EVIDENCE / 'native-forced-after-1535.png')
        clean = rgb555(EVIDENCE / 'mame-clean-4036.png')
        forced = rgb555(EVIDENCE / 'mame-forced-4036.png')
        changed = {i for i, (a, b) in enumerate(zip(before, after)) if a != b}
        self.assertEqual(len(changed), 1836)
        self.assertEqual(changed, {i for i, (a, b) in enumerate(zip(clean, forced)) if a != b})
        self.assertEqual(sum(before[i] == forced[i] for i in changed), 0)
        self.assertTrue(all(after[i] == forced[i] for i in changed))
        differences = [i for i, (a, b) in enumerate(zip(after, forced)) if a != b]
        self.assertEqual(len(differences), 178)
        self.assertTrue(all(210 <= i % 320 <= 271 and 12 <= i // 320 <= 19 for i in differences))


if __name__ == '__main__':
    unittest.main()
