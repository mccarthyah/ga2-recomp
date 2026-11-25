#!/usr/bin/env python3
"""Lift the supported V60 reset path into native C++ statements."""
import argparse
import hashlib
from pathlib import Path
import zipfile

CHIPS = {
    'epr-14961b.ic17': (0x20000, 'dc9d1f01770bd23ba5959e300badbc5093a149bc'),
    'epr-14958b.ic8': (0x20000, '5e5f457548906453eaa8d326c353b47353eab73d'),
    'epr-15148b.ic18': (0x40000, 'a9d60f801c12fd067e5ad1801a92c84edd13bd08'),
    'epr-15147b.ic9': (0x40000, '125ffd13204f48be23e20b281c42c2307888c40b'),
}
RESET = 0xfffff0
# The reset routine pushes this ROM address before RETIS. The runtime still
# reads the actual address from guest RAM and rejects untranslated targets.
GA2_EXCEPTION_CONTINUATIONS = {0x100559: 0x10055b}
MASK = 0xffffff


def load_program(path):
    chips = []
    with zipfile.ZipFile(path) as archive:
        for name, (size, digest) in CHIPS.items():
            if archive.getinfo(name).file_size != size:
                raise ValueError(f'{name}: wrong size')
            data = archive.read(name)
            if hashlib.sha1(data).hexdigest() != digest:
                raise ValueError(f'{name}: wrong SHA-1 for supported ga2 set')
            chips.append(data)
    first, second, even, odd = chips
    interleaved = bytearray(0x80000)
    interleaved[::2], interleaved[1::2] = even, odd
    return first * 4 + second * 4 + bytes(interleaved) * 2


class Unsupported(ValueError):
    pass


def rom_offset(address):
    address &= MASK
    if address >= 0xf00000:
        return address - 0xf00000
    if address < 0x200000:
        return address
    raise Unsupported(f'non-ROM instruction address 0x{address:06x}')


def hx(value):
    return f'0x{value:x}u'


def lift_instruction(rom, pc, return_targets=None):
    """Return (fallthrough, C++ effects), optionally with a conditional edge."""
    cursor = pc

    def take(size=1, signed=False):
        nonlocal cursor
        data = bytes(rom[rom_offset(cursor + i)] for i in range(size))
        cursor += size
        return int.from_bytes(data, 'little', signed=signed)

    def address(mode):
        if mode < 0x60:
            size = (1, 2, 4)[mode >> 5]
            displacement = take(size, signed=True) & 0xffffffff
            return f'(s.r[{mode & 31}] + {hx(displacement)})'
        if mode == 0xf3:
            return take(4)
        if mode == 0xf2:
            return (pc + take(4, signed=True)) & 0xffffffff
        raise Unsupported(f'address mode 0x{mode:02x}')

    def direct_address(mode):
        if mode not in (0xf2, 0xf3):
            raise Unsupported(f'indirect control-flow mode 0x{mode:02x}')
        return address(mode)

    def cpp_address(mode):
        value = address(mode)
        return hx(value) if isinstance(value, int) else value

    opcode = take()
    if opcode in (0xe8, 0x48):
        target = direct_address(take()) if opcode == 0xe8 else pc + take(2, signed=True)
        return target & MASK, f's.push32({hx(cursor)});', (cursor & MASK, None)
    if opcode == 0xca:
        return None, 's.pc = s.pop32() & 0xffffffu;'
    if opcode == 0x6a:
        return (pc + take(1, signed=True)) & MASK, '/* relative branch */'
    if opcode == 0xcd:
        return cursor, '/* nop */'
    if opcode == 0xb4:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.xor_word({flags & 31}, {mode & 31});'
    if opcode == 0x1d:
        flags, mode = take(), take()
        if 0x20 <= flags <= 0x3f and mode == 0xf4:
            value = take(2)
            return cursor, f's.r[{flags & 31}] = {hx(value)};'
    if opcode == 0xd6:
        return direct_address(take()) & MASK, '/* direct jump */'
    if opcode == 0x12 and take() == 0x80 and take() == 0xf4:
        value, dest = take(4), take()
        if 0xe0 <= dest <= 0xef:
            return cursor, f's.pr[{dest - 0xe0}] = {hx(value)};'
        raise Unsupported('LDPR selector mode')
    if opcode == 0x40:
        flags = take()
        if 0x20 <= flags <= 0x3f:
            source = cpp_address(take())
            return cursor, f's.r[{flags & 31}] = {source};'
        if flags == 0xa0:
            source = cpp_address(take())
            dest = take()
            if 0xa0 <= dest <= 0xbf:
                reg = dest & 31
                return cursor, f's.store_predecrement_word({reg}, {source});'
        raise Unsupported('MOVEAB format')
    if opcode == 0x2d:
        flags, mode = take(), take()
        if 0x20 <= flags <= 0x3f:
            if 0xe0 <= mode <= 0xef:
                return cursor, f's.r[{flags & 31}] = {hx(mode - 0xe0)};'
            if mode == 0xf4:
                value = take(4)
                return cursor, f's.r[{flags & 31}] = {hx(value)};'
        if flags >> 5 == 2 and mode >> 5 == 4:
            return cursor, f's.store_postincrement_word({flags & 31}, {mode & 31});'
        raise Unsupported('MOVW format')
    if opcode == 0x09:
        flags = take()
        if flags == 0xe0:
            src, dst = take(), take()
            if src >> 5 == dst >> 5 == 4:
                return cursor, f's.copy_postincrement({src & 31}, {dst & 31});'
        if flags == 0x80:
            mode = take()
            if mode == 0xf4 or 0xe0 <= mode <= 0xef:
                value = take() if mode == 0xf4 else mode - 0xe0
                dest = cpp_address(take())
                return cursor, f's.write8({dest}, {hx(value)});'
    if opcode == 0xc6:
        flags = take()
        if flags >> 5 == 5:
            target = (pc + take(2, signed=True)) & MASK
            return cursor, '', (target, f'--s.r[{flags & 31}] != 0')
    if opcode == 0xee:
        mode = take()
        if 0xe0 <= mode <= 0xef:
            return cursor, f's.r[31] -= 4; s.write32(s.r[31], {hx(mode - 0xe0)});'
    if opcode == 0xfa:
        mode = take()
        if 0xe0 <= mode <= 0xef:
            target = (return_targets or {}).get(pc)
            edges = ((target, None),) if target is not None else ()
            return None, f's.return_from_exception({mode - 0xe0});', *edges
        raise Unsupported('RETIS operand mode')
    raise Unsupported(f'opcode 0x{opcode:02x}')


def emit(rom, return_targets=None):
    def label(pc):
        return f'pc_{pc:06x}'

    lines = ['// Generated by tools/recompile.py; do not edit.',
             '#include "machine.h"', 'const char* run_reset(Machine& s) {',
             f'    goto {label(RESET)};']
    pending, seen, continuations = [RESET], set(), set()
    has_dispatch = False
    while pending:
        pc = pending.pop()
        if pc in seen:
            continue
        seen.add(pc)
        lines.extend((f'{label(pc)}:', f'    s.pc = {hx(pc)};'))
        if len(seen) > 4096:
            lines.append('    return "translation limit reached";')
            continue
        try:
            next_pc, statement, *edges = lift_instruction(rom, pc, return_targets)
        except Unsupported as error:
            lines.append(f'    return "{error}";')
            continue
        lines.append('    if (s.executed >= s.budget) return "instruction budget exhausted";')
        if statement:
            lines.append(f'    {statement}')
        lines.append('    ++s.executed;')
        for target, condition in edges:
            if condition is None:
                continuations.add(target)
            else:
                lines.append(f'    if ({condition}) goto {label(target)};')
            pending.append(target)
        if next_pc is None:
            has_dispatch = True
            lines.append('    goto dispatch_return;')
            continue
        next_pc &= MASK
        pending.append(next_pc)
        lines.append(f'    goto {label(next_pc)};')
    if has_dispatch:
        lines.extend(('dispatch_return:', '    switch (s.pc) {'))
        for target in sorted(continuations):
            lines.append(f'    case {hx(target)}: goto {label(target)};')
        lines.extend(('    default: return "untranslated return target";', '    }'))
    return '\n'.join([*lines, '}', ''])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--image', type=Path)
    args = parser.parse_args()
    try:
        rom = load_program(args.zip)
        args.output.write_text(emit(rom, GA2_EXCEPTION_CONTINUATIONS), encoding='utf-8')
        if args.image:
            args.image.write_bytes(rom)
    except (OSError, zipfile.BadZipFile, KeyError, ValueError) as error:
        parser.exit(1, f'recompile: {error}\n')


if __name__ == '__main__':
    main()
