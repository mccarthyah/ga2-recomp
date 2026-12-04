"""Prepare the V25 data view and inspect the ga2 reset/protection checkpoint."""
import argparse
import json
from pathlib import Path
import zipfile

if __package__:
    from .ga2_rom import MANIFEST, load_program, read_chips
else:
    from ga2_rom import MANIFEST, load_program, read_chips

CHIP = 'epr-14468-02.u3'
ADDRESS_BITS = (14, 11, 15, 12, 13, 4, 3, 7, 5, 10, 2, 8, 9, 6, 1, 0)
REFERENCE = ('https://github.com/mamedev/mame/blob/8cbf055b65859b7c60bc82f233dfdd0d2b3d9c06'
             '/src/mame/sega/segas32_m.cpp')
# At the checkpoint the V60 compares 48 even-addressed bytes against ROM.
WAKE_TABLE = 0x1009ff
WAKE_SIZE = 0x30


def unscramble(raw):
    if len(raw) != 0x10000:
        raise ValueError('expected a 64 KiB V25 ROM')
    # Address-line permutation applies to all reads; opcode translation does not.
    offsets = [0]
    raw_bit_for_input = {bit: 15 - column for column, bit in enumerate(ADDRESS_BITS)}
    for input_bit in range(16):
        contribution = 1 << raw_bit_for_input[input_bit]
        offsets += [address | contribution for address in offsets]
    return bytes(raw[address] for address in offsets)



def inspect_bootstrap(v25_data, entry):
    """Decode the verified V25 startup prefix through its first near call."""
    code = v25_data[entry:entry + 12]
    # Decode only opcode bytes. In particular ModR/M and immediates stay raw.
    if (len(code) != 12 or code[:2] != b'\x1f\x9d' or code[4:6] != b'\xf2\xd0'
            or code[6] != 0x7f or code[9] != 0x35):
        raise ValueError('unrecognized V25 bootstrap prefix')
    segment = int.from_bytes(code[2:4], 'little')
    stack_pointer = int.from_bytes(code[7:9], 'little')
    relative = int.from_bytes(code[10:12], 'little', signed=True)
    # The validated reset jump enters segment zero.
    return {'instructions': ['CLI', 'MOV AX,imm16', 'MOV SS,AX', 'MOV SP,imm16', 'CALL rel16'],
            'stack_segment': segment, 'stack_pointer_before_call': stack_pointer,
            'first_call_target': (entry + len(code) + relative) & 0xffff,
            'first_call_return_pc': entry + len(code)}


def lift_wake_copy(v25_data):
    """Evaluate the straight-line setup and counted copy at V25 PC 0x504.

    Check the encoded instructions rather than searching for a message to copy.
    This models the leaf routine only; the caller must set DS and ES.
    """
    code = v25_data[0x504:0x51d]
    # LEA SI,[abs16]; MOV DI,imm16; MOV CX,imm16; loop:
    # MOV DL,[SI]; MOV ES:[DI],DL; ADD SI,1; ADD DI,1; DEC CX; JNZ loop; RET.
    if (len(code) != 25 or code[:2] != b'\x44\x36' or code[4] != 0x4c
            or code[7] != 0xd8 or code[10:] != bytes.fromhex('83 14 9e 4e 15 8a c6 01 8a c7 01 2c 38 f2 c3')):
        raise ValueError('unrecognized V25 wake-up copy routine')
    source = int.from_bytes(code[2:4], 'little')
    dest = int.from_bytes(code[5:7], 'little')
    count = int.from_bytes(code[8:10], 'little')
    if count != WAKE_SIZE or source + count > len(v25_data) or dest != 0x80:
        raise ValueError('unexpected V25 wake-up copy operands')
    return source, dest, v25_data[source:source + count]

def inspect(program, v25_data, capture=None):
    if len(v25_data) != 0x10000:
        raise ValueError('expected a 64 KiB V25 data image')
    if v25_data[0xfff0] != 0x02:  # ga2 opcode table: 0x02 -> 0xea (far JMP)
        raise ValueError('unexpected V25 reset opcode')
    offset = int.from_bytes(v25_data[0xfff1:0xfff3], 'little')
    segment = int.from_bytes(v25_data[0xfff3:0xfff5], 'little')
    if segment != 0:
        raise ValueError('unexpected V25 reset code segment')
    entry = offset
    bootstrap = inspect_bootstrap(v25_data, entry)
    expected = program[WAKE_TABLE:WAKE_TABLE + WAKE_SIZE]
    if len(expected) != WAKE_SIZE:
        raise ValueError('V60 ROM is too short for the wake-up table')
    v25_offset, shared_offset, response = lift_wake_copy(v25_data)
    if response != expected:
        raise ValueError('V25 wake-up copy does not match the V60 ROM check')
    mismatches = None
    if capture is not None:
        if len(capture) != 2 * WAKE_SIZE:
            raise ValueError('expected a 96-byte V60 bus snapshot')
        mismatches = [0xa00100 + 2 * i for i, (actual, target) in enumerate(zip(capture[::2], response))
                      if actual != target]
        mismatches.extend(0xa00101 + 2 * i for i, byte in enumerate(capture[1::2]) if byte != 0xff)
        mismatches.sort()
    return {'reference': REFERENCE, 'reset_bus_pc': 0xffff0, 'reset_rom_offset': 0xfff0,
            'reset_raw_bytes': v25_data[0xfff0:0xfff5].hex(' '), 'reset_decoded_opcode': 0xea,
            'entry_pc': entry, 'bootstrap': bootstrap, 'v25_wake_copy_pc': 0x504, 'v25_wake_table_offset': v25_offset,
            'v25_wake_es_offset': shared_offset, 'v60_wake_table_pc': WAKE_TABLE,
            'capture_mismatch_bus_addresses': mismatches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom', type=Path, default=Path('ga2.zip'))
    parser.add_argument('--capture', type=Path)
    args = parser.parse_args()
    try:
        raw = read_chips(args.rom, {CHIP: MANIFEST['chips'][CHIP]})[CHIP]
        report = inspect(load_program(args.rom), unscramble(raw), args.capture.read_bytes() if args.capture else None)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        parser.exit(1, f'ga2_v25: {error}\n')
    print(json.dumps(report, indent=2))
    return 1 if report['capture_mismatch_bus_addresses'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
