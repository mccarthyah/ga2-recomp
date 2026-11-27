#!/usr/bin/env python3
"""Read-only audit of GA2 PC-indexed dispatch with arcade-decomp's decoder."""
import argparse
import json
from pathlib import Path
import re
import sys

from ga2_rom import load_program
from recompile import lift_instruction, Unsupported


def audit(rom, dis):
    memory = dis.FlatMemory(rom, len(rom) - 1)
    results = []
    for match in re.finditer(rb'[\xd7\xe9][\xc0-\xdf]\xf2....', rom, re.DOTALL):
        pc = match.start()
        instruction = dis.decode(memory, pc)
        base = pc + int.from_bytes(match[0][3:], 'little', signed=True)
        if not 0 <= base < len(rom) - 3 or instruction.length != 7:
            continue
        # Some tables start with a breakpoint placeholder, others have negative indices.
        first = base + 3 if rom[base:base + 3] == b'\xcd' * 3 else base
        entries = []
        for address in range(first, min(first + 3 * 256, len(rom) - 2), 3):
            if rom[address] != 0x7a:
                break
            entry = dis.decode(memory, address)
            if entry.length != 3 or entry.mnemonic != 'br' or not 0 <= entry.target < len(rom):
                break
            entries.append((address, entry.target))
        try:
            lifted = lift_instruction(rom, pc)
        except Unsupported:
            lifted = ()
        covered = {edge[0] for edge in lifted[2:] if edge[1] is not None}
        # Decode known negative entries as well, without assuming adjacent
        # branches belong to this table when there is no indexed access evidence.
        for address in sorted(covered):
            if 0 <= address < first and rom[address] == 0x7a:
                entry = dis.decode(memory, address)
                entries.append((address, entry.target))
        if len(entries) < 2:
            continue
        entries.sort()
        results.append({'pc': hex(pc), 'instruction': instruction.text, 'base': hex(base),
                        'decoded_entries': len(entries), 'covered_entries': len(covered),
                        'candidate_entries': [[hex(a), hex(t)] for a, t in entries if a not in covered]})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path, help='validated GA2 ROM ZIP')
    parser.add_argument('--arcade-decomp', required=True, type=Path, help='path to an arcade-decomp checkout')
    args = parser.parse_args()
    if not (args.arcade_decomp / 'v60/disassembler.py').is_file():
        parser.error('expected an arcade-decomp checkout containing v60/disassembler.py')
    sys.path.insert(0, str(args.arcade_decomp.resolve()))
    from v60 import disassembler
    print(json.dumps(audit(load_program(args.rom), disassembler), indent=2))


if __name__ == '__main__':
    main()
