#!/usr/bin/env python3
"""Read-only audit of GA2 PC-indexed dispatch with arcade-decomp's decoder."""
import argparse
import json
from pathlib import Path
import re
import sys

from ga2_rom import load_program
from recompile import GA2_OBJECT_CALLBACKS, lift_instruction, Unsupported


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


def audit_handler_stores(rom, dis):
    memory = dis.FlatMemory(rom, len(rom) - 1)
    dispatcher = dis.decode(memory, 0x132945)
    operand, = dispatcher.operands
    if dispatcher.mnemonic != 'jsr' or (operand.mode, operand.reg, operand.disp) != ('disp_indirect', 20, 2):
        raise ValueError('Unexpected object dispatcher instruction')
    stores = []
    # Skip the repeated low ROM windows below the gameplay code.
    for match in re.finditer(rb'\x2d\x80\xf4|\x40\x80[\xf2\xf3]', rom[0x60000:]):
        pc = 0x60000 + match.start()
        instruction = dis.decode(memory, pc)
        if instruction.mnemonic not in ('mov.w', 'movea.b') or len(instruction.operands) != 2:
            continue
        source, dest = instruction.operands
        if dest.mode != 'disp' or dest.disp != operand.disp or not 0x60000 <= source.value < 0x140000:
            continue
        target = dis.decode(memory, source.value)
        if target.flow == dis.FLOW_INVALID:
            continue
        stores.append({'pc': hex(pc), 'instruction': instruction.text, 'target': hex(source.value),
                       'first_instruction': target.text, 'known': source.value in GA2_OBJECT_CALLBACKS,
                       'same_base_register': dest.reg == operand.reg})
    return stores


def translated_sites(path):
    """Read instruction PCs from either generated C++ layout."""
    text = path.read_text(encoding='utf-8')
    sites = {int(pc, 16) for pc in re.findall(r'\bs\.pc = 0x([0-9a-f]+)u;', text)}
    if not sites:
        raise ValueError(f'No translated instruction sites found in {path}')
    return sites


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path, help='validated GA2 ROM ZIP')
    parser.add_argument('--arcade-decomp', required=True, type=Path, help='path to an arcade-decomp checkout')
    parser.add_argument('--handler-stores', action='store_true',
                        help='audit immediate and MOVEA stores into possible object handler fields instead')
    parser.add_argument('--generated', type=Path, metavar='RESET_CPP',
                        help='keep only instruction sites present in the current generated C++')
    parser.add_argument('--new-object-handlers', action='store_true',
                        help='keep only new R20+2 stores with translated source instructions')
    args = parser.parse_args()
    if args.new_object_handlers and not (args.handler_stores and args.generated):
        parser.error('--new-object-handlers requires --handler-stores and --generated')
    if not (args.arcade_decomp / 'v60/disassembler.py').is_file():
        parser.error('expected an arcade-decomp checkout containing v60/disassembler.py')
    sys.path.insert(0, str(args.arcade_decomp.resolve()))
    from v60 import disassembler
    run = audit_handler_stores if args.handler_stores else audit
    rom = load_program(args.rom)
    rows = run(rom, disassembler)
    if args.generated:
        sites = translated_sites(args.generated)
        rows = [row for row in rows if int(row['pc'], 16) in sites]
    if args.new_object_handlers:
        shortlist = []
        for row in rows:
            if row['known'] or not row['same_base_register']:
                continue
            try:
                lift_instruction(rom, int(row['pc'], 16))
            except Unsupported:
                continue
            shortlist.append(row)
        rows = shortlist
    print(json.dumps(rows, indent=2))


if __name__ == '__main__':
    main()
