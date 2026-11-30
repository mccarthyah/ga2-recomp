#!/usr/bin/env python3
"""Verify the complete ga2 set and optionally prepare local analysis images."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from ga2_rom import MANIFEST, assemble, read_chips, reset_info
from ga2_v25 import inspect as inspect_v25, unscramble


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, nargs='?', default=Path('ga2.zip'))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--verify-only', action='store_true')
    mode.add_argument('--output', type=Path, default=Path('build/roms'))
    args = parser.parse_args()
    try:
        specs = MANIFEST['chips']
        chips = read_chips(args.archive, specs)
        regions = assemble(chips, specs, MANIFEST['regions'])
        reset = reset_info(regions['v60'])
        if not args.verify_only:
            images = {f'ga2_{region}.bin': data for region, data in regions.items()}
            images['ga2_z80.bin'] = chips['epr-14945.ic36']
            images['ga2_v25_data.bin'] = unscramble(regions['v25'])
            report = {
                'set': MANIFEST['set'], 'revision': MANIFEST['revision'], 'source': MANIFEST['source'],
                'verified_chips': specs, 'v60_reset': reset,
                'v25_analysis': inspect_v25(regions['v60'], images['ga2_v25_data.bin']),
                'images': {name: {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
                           for name, data in images.items()},
                'v60_rom_windows': [
                    {'start': 0, 'end': 0x1fffff, 'rom_offset': 0},
                    {'start': 0xf00000, 'end': 0xffffff, 'rom_offset': 0},
                ],
                'protection': {'cpu': 'NEC V25', 'image': 'raw ROM, opcode translation not applied',
                               'v25_rom_windows': [[0, 0xffff], [0xf0000, 0xfffff]],
                               'v25_dual_port_window': [0x10000, 0x1ffff],
                               'v60_dual_port_window': [0xa00000, 0xa00fff],
                               'v60_byte_lane': 'low'},
            }
            args.output.mkdir(parents=True, exist_ok=True)
            for name, data in images.items():
                (args.output / name).write_bytes(data)
            (args.output / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(f'Validated {len(chips)} ga2 chips ({sum(map(len, chips.values())):,} bytes) by size, CRC32, and SHA-1')
        print(f'V60 reset: bus 0x{reset["bus_pc"]:06x} -> ROM 0x{reset["rom_offset"]:06x}; '
              f'JMP 0x{reset["entry_pc"]:06x}')
        if not args.verify_only:
            print(f'Prepared {len(images)} images and report.json in {args.output}')
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        parser.exit(1, f'prep_ga2: {error}\n')


if __name__ == '__main__':
    main()
