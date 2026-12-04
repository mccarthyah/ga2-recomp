#!/usr/bin/env python3
"""Instrument the generated native decrement at guest PC 0x101642.

The output is a separate generated C++ file, not a runtime or ROM patch. It
prints the address and old byte to stderr without changing guest state.
"""
import argparse
from pathlib import Path


def instrument(source):
    needle = ('pc_101642:\n    s.pc = 0x101642u;\n'
              '    if (s.poll_board_interrupt()) return resume_irq(s);\n'
              '    if (s.executed >= s.budget) return "instruction budget exhausted";\n'
              '    s.decrement_byte_at((s.r[21] + 0x30u));')
    if source.count(needle) != 1 or source.count('#include "machine.h"') != 1:
        raise ValueError('unexpected generated counter instruction')
    replacement = needle.replace('    s.decrement_byte_at',
        '    std::fprintf(stderr, "COUNTER_DEC %08x %u\\n", s.r[21] + 0x30u, '
        'unsigned(s.read8(s.r[21] + 0x30u)));\n    s.decrement_byte_at')
    return source.replace('#include "machine.h"', '#include "machine.h"\n#include <cstdio>', 1).replace(needle, replacement, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path, help='new generated C++ file')
    args = parser.parse_args()
    result = instrument(args.source.read_text(encoding='utf-8'))
    with args.output.open('x', encoding='utf-8') as output:
        output.write(result)


if __name__ == '__main__':
    main()
