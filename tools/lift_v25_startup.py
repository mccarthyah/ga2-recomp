#!/usr/bin/env python3
"""Emit the statically lifted, trace-confirmed GA2 V25 startup RAM effects."""
import sys
from pathlib import Path

from ga2_rom import MANIFEST, read_chips
from ga2_v25 import CHIP, inspect_bootstrap, lift_wake_copy, unscramble


def emit(rom):
    # Reject any instruction changes before applying the specialized translation.
    for address, signature in {
        0xfff0: '02 00 04 00 00',
        0x400: '1f 9d 00 10 f2 d0 7f 00 08 35 18 00',
        0x40c: '9d 00 00 f2 d8 9d 00 10 f2 c0 fb 00 00 35 31 01 35 e5 00 35 b9 00 af fe',
        0x424: '9d 00 00 f2 d8 9d 00 ff f2 c0 d8 09 00 44 36 00 10 05 3c 83 54 02 9e 4e 15 8a c6 04 2c 38 f2 c3',
        0x4db: '44 36 f4 04 4c 00 00 d8 10 00 83 14 9e 4e 15 8a c6 01 8a c7 01 2c 38 f2 c3',
        0x54d: '4c 00 00 d8 00 04 bb 00 9e 4e 15 8a c7 01 2c 38 f7 c3',
    }.items():
        code = bytes.fromhex(signature)
        if rom[address:address + len(code)] != code:
            raise ValueError(f'unrecognized V25 startup code at {address:#x}')
    _, dest, wake = lift_wake_copy(rom)
    stack = inspect_bootstrap(rom, 0x400)['stack_pointer_before_call'] - 2
    lines = ['// Generated from the verified V25 ROM. Do not edit.',
             'inline void v25_startup(Machine& m) {',
             '    // 0424 configures V25 internal peripherals; not modeled here.',
             '    // 054d clears the first 0x400 bytes of shared RAM.',
             '    std::fill_n(m.v25_shared.begin(), 0x400, 0);']
    for pc, offset, data in [(0x504, dest, wake), (0x4db, 0, rom[0x4f4:0x504])]:
        lines += [f'    // {pc:04x}: copy ROM data into shared RAM.',
                  f'    constexpr std::uint8_t data_{pc:x}[] = {{{", ".join(hex(b) for b in data)}}};',
                  f'    std::copy_n(data_{pc:x}, sizeof(data_{pc:x}), m.v25_shared.begin() + {offset});']
    lines += ['    // 041f CALL leaves its return word on the shared stack; 0422 spins.',
              f'    m.v25_shared[{stack}] = 0x22;', f'    m.v25_shared[{stack + 1}] = 0x04;',
              '    m.v25_started = true;', '}']
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    raw = read_chips(Path(sys.argv[1]), {CHIP: MANIFEST['chips'][CHIP]})[CHIP]
    Path(sys.argv[2]).write_text(emit(unscramble(raw)), encoding='ascii')
