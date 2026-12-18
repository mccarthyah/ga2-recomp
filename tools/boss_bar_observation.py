#!/usr/bin/env python3
"""Observe a particular native 320-wide boss-bar row, not authoritative health.

Accepts PNGs emitted by stress_native_play.save_png (8-bit RGB, filter 0).
A missing/obscured/different bar raises an error rather than implying a clear.
The fixed colors and coordinates were observed only in this encounter.
"""
import argparse
import json
from pathlib import Path
import struct
import zlib

YELLOW = bytes((231, 198, 0))
RED = bytes((107, 16, 33))


def read_native_png(path):
    data = Path(path).read_bytes()
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('not a PNG')
    offset, compressed, ihdr = 8, bytearray(), None
    while offset < len(data):
        if offset + 12 > len(data):
            raise ValueError('truncated PNG chunk')
        size = int.from_bytes(data[offset:offset + 4], 'big')
        kind = data[offset + 4:offset + 8]
        end = offset + 12 + size
        if end > len(data):
            raise ValueError('truncated PNG chunk data')
        payload = data[offset + 8:offset + 8 + size]
        crc = int.from_bytes(data[offset + 8 + size:end], 'big')
        if zlib.crc32(kind + payload) != crc:
            raise ValueError('PNG CRC mismatch')
        if kind == b'IHDR':
            if ihdr is not None or len(payload) != 13:
                raise ValueError('invalid IHDR')
            ihdr = struct.unpack('>IIBBBBB', payload)
        elif kind == b'IDAT':
            compressed.extend(payload)
        elif kind == b'IEND':
            break
        offset = end
    if ihdr != (320, 224, 8, 2, 0, 0, 0):
        raise ValueError('expected native 320x224 RGB PNG')
    raw = zlib.decompress(compressed)
    stride = 1 + 320 * 3
    if len(raw) != stride * 224 or any(raw[y * stride] != 0 for y in range(224)):
        raise ValueError('expected unfiltered native RGB rows')
    return b''.join(raw[y * stride + 1:(y + 1) * stride] for y in range(224))


def observe_bar(rgb):
    if len(rgb) != 320 * 224 * 3:
        raise ValueError('expected 320x224 RGB frame')
    row = rgb[200 * 320 * 3:201 * 320 * 3]
    pixels = [row[x * 3:x * 3 + 3] for x in range(64, 255)]
    yellow, red = pixels.count(YELLOW), pixels.count(RED)
    # The bar row has about 189 solid yellow/red pixels and two separator pixels.
    # A different scene or obscured/animated HUD is deliberately unclassifiable.
    if yellow + red < 170:
        raise ValueError('expected boss bar not reliably visible')
    return {'yellow_pixels': yellow, 'red_pixels': red,
            'other_pixels': len(pixels) - yellow - red,
            'qualification': 'visible-color count, not verified enemy HP or a clear'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('png', type=Path)
    args = parser.parse_args()
    print(json.dumps(observe_bar(read_native_png(args.png)), indent=2))


if __name__ == '__main__':
    main()
