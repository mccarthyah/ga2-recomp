"""MAME ga2 (World, Rev B) ROM validation and byte-exact region assembly."""
import hashlib
import json
from pathlib import Path
import zipfile
import zlib

MANIFEST = json.loads(Path(__file__).with_name('ga2_manifest.json').read_text(encoding='utf-8'))
RESET = 0xfffff0
MASK = 0xffffff


def read_chips(path, specs):
    chips = {}
    with zipfile.ZipFile(path) as archive:
        members = {}
        for member in archive.infolist():
            name = member.filename.replace('\\', '/').rsplit('/', 1)[-1]
            if name in specs:
                if name in members:
                    raise ValueError(f'{name}: duplicate archive member')
                members[name] = member
        for name, spec in specs.items():
            member = members.get(name)
            if member is None:
                raise ValueError(f'{name}: missing ROM chip')
            if member.file_size != spec['size']:
                raise ValueError(f'{name}: wrong size (expected {spec["size"]}, got {member.file_size})')
            data = archive.read(member)
            if f'{zlib.crc32(data):08x}' != spec['crc32'] or hashlib.sha1(data).hexdigest() != spec['sha1']:
                raise ValueError(f'{name}: CRC32 or SHA-1 does not match the supported set')
            chips[name] = data
    return chips


def assemble(chips, specs, sizes):
    regions = {name: bytearray(size) for name, size in sizes.items()}
    for name, data in chips.items():
        spec = specs[name]
        group, stride = spec['group'], spec['stride']
        span = len(data) // group * stride
        output = regions[spec['region']]
        for repeat in range(spec['repeats']):
            base = spec['offset'] + repeat * span
            for lane in range(group):
                start = base + lane
                output[start:start + span:stride] = data[lane::group]
    return {name: bytes(data) for name, data in regions.items()}


def load_program(path):
    specs = {name: spec for name, spec in MANIFEST['chips'].items() if spec['region'] == 'v60'}
    return assemble(read_chips(path, specs), specs, {'v60': MANIFEST['regions']['v60']})['v60']


def program_offset(address):
    address &= MASK
    if address < 0x200000:
        return address
    if address >= 0xf00000:
        return address - 0xf00000
    raise ValueError(f'non-ROM instruction address 0x{address:06x}')


def reset_info(program):
    offset = program_offset(RESET)
    window = program[offset:offset + 16]
    if len(window) != 16 or window[:2] != b'\xd6\xf3':
        raise ValueError('expected a V60 JMP with absolute addressing at reset')
    entry = int.from_bytes(window[2:6], 'little') & MASK
    entry_offset = program_offset(entry)
    return {'bus_pc': RESET, 'rom_offset': offset, 'reset_bytes': window.hex(' '),
            'instruction': 'JMP absolute', 'entry_pc': entry,
            'entry_bytes': program[entry_offset:entry_offset + 16].hex(' ')}
