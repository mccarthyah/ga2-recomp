#!/usr/bin/env python3
"""Lift the supported V60 reset path into native C++ statements."""
import argparse
import json
import re
from pathlib import Path
import zipfile

if __package__:
    from .ga2_rom import MASK, RESET, load_program, program_offset
else:
    from ga2_rom import MASK, RESET, load_program, program_offset

# The runtime reads the actual address from the guest stack and rejects
# untranslated targets. This continuation seeds static discovery.
GA2_EXCEPTION_CONTINUATIONS = {0x100559: 0x10055b}


# Statically verified or replay-observed targets for JSR [2[R20]].
GA2_OBJECT_CALLBACKS = (
    # Scene 4 mounted combat and palace object installers.
    0x098451, 0x0984cb, 0x08163a,
    0x069e99, 0x069fe7, 0x06a017, 0x06a04a, 0x06a0e2, 0x06a0eb, 0x06a10e,
    0x06a197, 0x06a1a0, 0x06a1bb, 0x06a1ff, 0x06a208, 0x06a223, 0x06a33a,
    0x06a481, 0x06a491, 0x06a4a1, 0x06a4ab, 0x06a587, 0x06a63e, 0x06a707, 0x06a7d7,
    0x06d09b, 0x06d162, 0x06d203,
    0x10f09f, 0x063464, 0x0645a0, 0x06531f, 0x069da3, 0x07008b, 0x082dba, 0x082e56, 0x082e8a, 0x082f5d, 0x082fdb, 0x083092, 0x083282, 0x097bcd, 0x097bda, 0x069d23, 0x06dad3, 0x11ad08, 0x11afe8, 0x103c01, 0x106086, 0x08b93f, 0x074369, 0x09b2b1, 0x09b19f, 0x09a5e3, 0x09a1b4, 0x09a14b, 0x06cec9, 0x067eed,
    0x138196, 0x13847d, 0x1382e9, 0x064200, 0x06440c, 0x104fb4, 0x063c2d, 0x064764, 0x101e19,
    # Scene 5 callback installers in 0x06099e–0x061155 (object field +2).
    0x060a61, 0x060ae9, 0x060a78, 0x060ab5, 0x060a8e, 0x060b08, 0x060b41,
    0x060bf3, 0x060bda, 0x060c6d, 0x060e56, 0x060e04, 0x060fee, 0x06107d,
    0x0723c2,  # Observed just after the Scene 5 title.
    0x06ab0e,  # Observed in the Scene 5 storage hall.
    0x08dde7, 0x08ddda, 0x08ddcc, 0x08ddf4, 0x08dd5f, 0x08de21,  # Scene 5 enemy state installers.
    0x09020b,  # Observed after the Scene 5 transition.
    0x08dbba, 0x08dc6f, 0x09030a,  # Related late-scene callback installers.
    0x090408, 0x09045d, 0x0904bb, 0x09065c, 0x0905c5, 0x090607,  # Observed in the outdoor arena after the interior fight.
    0x11cb74,  # Observed during the outdoor arena battle.
    0x1187c4,  # Goah combat continuation stored at 0x1117d6.
    0x09003e, 0x090047,  # Post-boss ship callbacks.
    0x06525e,  # Observed in Stage 5 pair replays.
    0x06ace2, 0x06ad7b, 0x06ae2b, 0x06ae3b,  # Post-ship cinematic and observed post-Fin callback.
    0x08fb2b, 0x08fbc4, 0x08fdfa, 0x08fc79, 0x08fdcc,  # Late ship boss callback chain.
    0x08e790, 0x08e824, 0x08e95a, 0x08eb64, 0x08ec7f, 0x08ec4e, 0x08eca3,
    0x101ca1, 0x064483, 0x105054, 0x105063, 0x064718, 0x0647ef, 0x06148e, 0x064d1e, 0x06f780,
    0x0670b4, 0x067177, 0x06f8b4, 0x06f94b, 0x06f9e2, 0x06fa5b, 0x06fae6, 0x06fb78, 0x06fc7a,
    0x06fbf6, 0x06fd03, 0x06fd7e, 0x065b8f, 0x072811, 0x072880, 0x064e51, 0x1052f3, 0x13386f,
    0x06627c, 0x11cc45, 0x11cfa4, 0x11d08e, 0x11cacb, 0x11cb23, 0x11d052, 0x135313, 0x11d070,
    0x11d0d7, 0x11c948, 0x07464e, 0x06634d, 0x1072e2, 0x107242, 0x066544, 0x073f40, 0x765a0,
    0x94db8, 0x07660e, 0x094dc5, 0x9a02d, 0x1151b0, 0x956cc, 0x67d62, 0x653a8, 0x77b3f,
    0x101291, 0x1012a2, 0x6325f, 0x644ef, 0x63588, 0x636ad, 0x1383f8, 0x13840b, 0x138415,
    0x10e6b3, 0x108791, 0x10b86f, 0x10900d, 0x11d675, 0x11dbc7, 0x74775, 0x11d210, 0x11da48,
    0x11dc9d, 0x11d38c, 0x11da87, 0x11d3a4, 0x11d688, 0x11d75c, 0x11d837, 0x11d4a4, 0x11d916,
    0x11d375, 0x11d942, 0x11d9f1, 0x11da68, 0x11dad0, 0x11d4aa, 0x1384cc, 0x1383c0, 0x1383ef,
    0x07496c, 0x1351d8, 0x074559, 0x06ce94, 0x09a5fc, 0x09aee9, 0x6e9c8, 0x7147a, 0x6b071, 0x6eb5f, 0x6901b, 0x13419a, 0x86fe6, 0x9a5aa, 0x698ee, 0x07282a, 0x6c54b, 0x6c609, 0x6dcdd, 0x06dcae, 0x06dea1, 0x9a2c3, 0x6c1ad, 0x6c2a7, 0x0765b9, 0x6efa9, 0x6f04d, 0x6ee58, 0x6ed64, 0x92107, 0x6c257, 0x06c28f, 0x6c2d4, 0x092114, 0x8423f, 0x8424c, 0x70d9c, 0x70e5c, 0x70eee, 0x70a48, 0x70c03, 0x6aeaf, 0x8bdc1, 0x8be1f, 0x7016f, 0x702e4, 0x704d1, 0x7056f, 0x70392, 0x703a2, 0x69c3b, 0x69d23, 0x6a9e8, 0x6a8e8, 0x67f0b, 0x70f90, 0x71142, 0x711d9, 0x9a37b, 0x604fe, 0x6053f, 0x60789, 0x6051e, 0x135283, 0x68950, 0x06e55e, 0x07a9f6, 0x06761a, 0x07c275, 0x07c1e5, 0x07c1cc, 0x06c8de, 0x0677b2, 0x06c7e9, 0x06c73a, 0x11e75f, 0x11e477, 0x079396, 0x079426, 0x07937d, 0x1359ca, 0x067ecf, 0x078096, 0x085e37, 0x085e01, 0x1117dc, 0x077f21, 0x077e68, 0x092a15, 0x06cf1f, 0x06cfdd, 0x08844c, 0x071487, 0x06f14e,
    # Scene 1 spawn list handlers (0x136f46..): 0x1371ff observed at the 0x132945 stop
    # and stored by 0x1371e4; 0x1379f2 is stored by 0x13798f (static, not yet observed).
    0x1371ff, 0x1379f2,
    # 0x136e4e observed at the 0x132945 stop (stored by 0x136e1e). The rest are stored by
    # whitelisted spawn handlers (static only): 0x136dec, 0x137287, 0x1373bc, 0x1375xx-0x137863
    # (nine stores of 0x1378bf), 0x137d10, 0x137d55, 0x137e3b.
    0x136e4e, 0x136e82, 0x1372fb, 0x1373f1, 0x1378bf, 0x137d9c, 0x137dad, 0x137e86,
    # 0x1373fa observed at the 0x132945 stop (stored by 0x1373f1). Static state-chain stores:
    # 0x136e68 (0x136e5f), 0x13732e (0x137325), 0x1378c8/0x1378ee/0x137914 (0x1378bf/e5/0b).
    0x1373fa, 0x136e68, 0x13732e, 0x1378c8, 0x1378ee, 0x137914,
    # 0x135082 observed at the 0x132945 stop (stored by 0x134f82).
    0x135082,
    # 0x08566a observed at the 0x132945 stop (stored by 0x08563e); 0x08fc6a static (stored by 0x08fbf1).
    0x08566a, 0x08fc6a,
    # 0x09bfa5 observed at the 0x132945 stop (stored by 0x09bf96).
    0x09bfa5, 0x09c0a0,  # 0x09c0a0 observed (stored by 0x09c014)
    # 0x06b3ec observed (stored by 0x06b28b/0x06b351); 0x06b56c static (stored by 0x06b47e, same routine).
    0x06b3ec, 0x06b56c,
)

class Unsupported(ValueError):
    pass


def post_fin_script_targets(rom):
    """Decode the bounded post-Fin timed spawn lists used by JSR [R10]."""
    # 0x061ea2 installs the schedule at 0x0624b6; 0x061f3b reads
    # callbacks from each counted list before the call at 0x061f3e.
    if (rom[0x061ea2:0x061eac] != bytes.fromhex('40 80 f2 14 06 00 00 39 3c 2d')
            or rom[0x061f3b:0x061f40] != bytes.fromhex('2d 6a 93 e8 6a')):
        raise ValueError('Unexpected post-Fin script dispatcher layout')
    targets = []
    previous_time = -1
    for address in range(0x0624b6, 0x06258e, 6):
        when = int.from_bytes(rom[address:address + 2], 'little')
        table = int.from_bytes(rom[address + 2:address + 6], 'little')
        if when <= previous_time or not 0x06258e <= table <= 0x06266e:
            raise ValueError('Unexpected post-Fin schedule')
        previous_time = when
        count = int.from_bytes(rom[table:table + 2], 'little')
        if not 1 <= count <= 2 or table + 2 + count * 4 > 0x062674:
            raise ValueError('Unexpected post-Fin spawn list')
        for entry in range(table + 2, table + 2 + count * 4, 4):
            target = int.from_bytes(rom[entry:entry + 4], 'little')
            if not 0x061fcd <= target < 0x0624b6:
                raise ValueError('Unexpected post-Fin spawn callback')
            targets.append(target)
    if previous_time != 0x142c:
        raise ValueError('Unexpected post-Fin schedule terminator')
    return tuple(dict.fromkeys(targets))


def rom_offset(address):
    try:
        return program_offset(address)
    except ValueError as error:
        raise Unsupported(str(error)) from error


def hx(value):
    return f'0x{value:x}u'


def lift_instruction(rom, pc, return_targets=None, indirect_calls=None):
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
        if 0x60 <= mode < 0x80:
            return f's.r[{mode & 31}]'
        if 0x80 <= mode < 0xe0:
            size = (1, 2, 4)[(mode - 0x80) >> 5]
            displacement = take(size, signed=True) & 0xffffffff
            return f's.read32(s.r[{mode & 31}] + {hx(displacement)})'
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

    def indexed_address(mode, width):
        base = take()
        if mode >> 5 != 6 or (base >= 0xe0 and base not in (0xf2, 0xf3)):
            raise Unsupported('indexed register-indirect operand')
        return f'{cpp_address(base)} + {width}u * s.r[{mode & 31}]'

    opcode = take()
    # The shared spell affordability routine has already checked the cost;
    # practice skips only the potion debit, not the cast or its side effects.
    if pc == 0x106304 and opcode == 0x09 and rom[rom_offset(cursor):rom_offset(cursor) + 3] == b"\x00\x15\x3c":
        return cursor + 3, 'if (!s.practice_lock_magic) s.write8(s.r[21] + 0x3cu, s.r[0]);'
    # Byte damage is shared with enemies. Only suppress the write when the
    # return PC identifies one of the four playable characters' hit routines.
    if pc == 0x13420b and opcode == 0x09 and rom[rom_offset(cursor):rom_offset(cursor) + 3] == b"\x00\x14\x6c":
        return cursor + 3, 's.apply_practice_player_damage();'
    # Dark-cave dispatchers share a contiguous run of ROM branch stubs.
    # Each site has its own base and register; offsets may be negative.
    dark_cave_jumps = {
        0x7c3b7: (0, 1),
        0x7cb3d: (1, 98),
        0x7cb48: (3, 92),
    }
    if pc in dark_cave_jumps:
        index, bias = dark_cave_jumps[pc]
        start, count = 0x7dcf3, 102
        base = start + bias * 3
        entries = tuple(start + i * 3 for i in range(count))
        if (opcode != 0xd7 or take() != (0xc0 | index) or take() != 0xf2
                or pc + take(4, signed=True) != base
                or any(rom[rom_offset(entry)] != 0x7a for entry in entries)):
            raise Unsupported('unexpected dark-cave jump table layout')
        return None, "", *((entry, f's.r[{index}] == {hx((entry - base) & 0xffffffff)}')
                           for entry in entries)

    # Audited PC-relative V60 branch-stub tables. Each row records the
    # instruction's base and the bounded span around it, not guessed pointers.
    audited_jumps = {
        0x693d1: (0x693d8, 0, 0, 3),
        0x8a6dd: (0x8bf4d, 3, 86, 10),
        0x8aca4: (0x8bf4d, 3, 86, 10),
        0x8a638: (0x8be4b, 0, 0, 96),
        0x694bf: (0x694c6, 0, 0, 3),
        0x68e1d: (0x68e24, 0, 0, 2),
        0x68424: (0x6842b, 0, 0, 2),
        0x6e15c: (0x6e163, 0, 0, 5),
        0x9b341: (0x9b4c9, 0, 0, 4),
        0x6ccd0: (0x6ccd7, 0, 0, 3),
        0x6f2f4: (0x6f2fb, 0, 0, 2),
        0x6f48a: (0x6f491, 0, 0, 3),
        0x6f5c1: (0x6f5c8, 0, 0, 3),
        0x6b9fa: (0x6ba01, 0, 0, 9),
        0x67a85: (0x67a8c, 0, 0, 3),
        0x67c8e: (0x67c95, 0, 0, 3),
        0x9b6b0: (0x9b6b7, 0, 0, 2),
        0x9b55a: (0x9b561, 0, 0, 3),
        0x68720: (0x68727, 0, 0, 2),
        0x68629: (0x68630, 0, 0, 3),
        0x9a2a2: (0x9a2a9, 0, 0, 4),
        0x9a1cf: (0x9a1d6, 0, 0, 4),
        0x68011: (0x68018, 0, 0, 2),
        0x600f2: (0x600f9, 0, 0, 6),
        0x7f5eb: (0x808b1, 3, 91, 6),
        0x7ef4d: (0x807a0, 0, 0, 97),
        0x817b3: (0x832c2, 0, 0, 94),
        0x81f69: (0x833ca, 3, 88, 6),
        0x9288a: (0x92e8b, 3, 31, 10),
        0x111e86: (0x112365, 3, 34, 10),
        # Goah combat state table: 44 contiguous three-byte branch stubs.
        0x11884c: (0x119075, 0, 0, 44),
        0x118e72: (0x1190db, 3, 34, 10),
    }
    if pc in audited_jumps:
        base, index, before, after = audited_jumps[pc]
        entries = tuple(base + 3 * i for i in range(-before, after))
        if (opcode != 0xd7 or take() != (0xc0 | index) or take() != 0xf2
                or pc + take(4, signed=True) != base
                or any(rom[rom_offset(entry)] != 0x7a for entry in entries)):
            raise Unsupported('unexpected audited jump table layout')
        return None, "", *((entry, f's.r[{index}] == {hx((entry - base) & 0xffffffff)}')
                           for entry in entries)

    indexed_calls = {
        0x8a629: (0x8bee7, 44, 8, 0),
        0x729ad: (0x74a54, 47, 8, 0),
        0x76747: (0x782f8, 47, 8, 0),
        0x79570: (0x7acc3, 47, 8, 0),
        0x7eee2: (0x80842, 43, 8, 0),
        0x7ef3e: (0x80842, 43, 8, 0),
        0x81778: (0x8335e, 42, 8, 0),
        0x7c344: (0x7dd98, 47, 8, 0),
        0x7c3a8: (0x7dd98, 47, 8, 0),
        0x794de: (0x7acc3, 47, 8, 0),
        0x842ee: (0x85ee8, 44, 8, 0),
        0x100d70: (0x100e48, 3, 1, 0),
        0x100ddc: (0x1026f8, 14, 2, 0),
        0x10b8d3: (0x10d662, 55, 8, 3),
        0x1087f5: (0x10a6f8, 55, 8, 3),
        0x10e717: (0x110560, 55, 8, 3),
        0x100ff7: (0x1026f8, 14, 2, 0),
        0x101eb5: (0x1020aa, 8, 0, 3),
        0x105357: (0x1074b1, 55, 8, 3),
        0x07292d: (0x074a54, 47, 8, 0),
        0x11ca04: (0x11dcdf, 4, 0, 0),
        0x0766e3: (0x0782f8, 47, 8, 0),
        0x087077: (0x088864, 44, 8, 0),
        0x08defa: (0x09071b, 43, 8, 0),
    }
    if opcode == 0xe9 and pc in indexed_calls:
        expected, count, index, offset = indexed_calls[pc]
        if take() == (0xc0 | index) and take() == 0xf2:
            base = (pc + take(4, signed=True)) & MASK
            entries = tuple(base + offset + 3 * i for i in range(count))
            if pc in (0x1087f5, 0x10b8d3, 0x10e717):
                entries = (base - 9, base - 6, base - 3, *entries)
            if base == expected and all(rom[rom_offset(entry)] == 0x7a for entry in entries):
                if pc == 0x105357 and rom[base:base + 3] == b'\xcd\xcd\xcd':
                    if rom[base - 3] == 0x7a:
                        entries = (base - 3, *entries)
                    entries = (base, *entries)
                edges = tuple((entry, f's.r[{index}] == {hx((entry - base) & 0xffffffff)}') for entry in entries)
                guard = ' || '.join(condition for _, condition in edges)
                return None, (f'if (!({guard})) {{ return "untranslated indexed call target"; }} '
                              f's.push32({hx(cursor)});'), *edges, (cursor, None)
    if opcode in (0xe8, 0x48):
        target = (indirect_calls or {}).get(pc)
        if opcode == 0xe8 and target is not None:
            mode = take()
            if 0x60 <= mode <= 0x7f:
                operand = f's.r[{mode & 31}]'
            elif mode >> 5 == 4:
                displacement = hx(take(signed=True) & 0xffffffff)
                operand = f's.read32(s.r[{mode & 31}] + {displacement})'
            elif mode >> 5 == 5:
                displacement = hx(take(2, signed=True) & 0xffffffff)
                operand = f's.read32(s.r[{mode & 31}] + {displacement})'
            else:
                raise Unsupported('unexpected indirect call operand')
            if isinstance(target, tuple):
                checks = tuple((dest, f'({operand} & 0xffffffu) == {hx(dest)}') for dest in target)
                guard = ' || '.join(condition for _, condition in checks)
                return None, (f'if (!({guard})) {{ return "untranslated indirect call target"; }} '
                              f's.push32({hx(cursor)});'), *checks, (cursor, None)
            return target, (f'if (({operand} & 0xffffffu) != {hx(target)}) '
                            '{ return "untranslated indirect call target"; } '
                            f's.push32({hx(cursor)});'), (cursor, None)
        target = direct_address(take()) if opcode == 0xe8 else pc + take(2, signed=True)
        return target & MASK, f's.push32({hx(cursor)});', (cursor & MASK, None)
    if opcode == 0xca:
        return None, 's.pc = s.pop32() & 0xffffffu;'
    if opcode in (0x6a, 0x7a):
        return (pc + take(1 if opcode == 0x6a else 2, signed=True)) & MASK, '/* relative branch */'
    if opcode in (0x60, 0x61, 0x70, 0x71, 0x62, 0x63, 0x64, 0x65, 0x66, 0x67, 0x68, 0x69, 0x6c, 0x6d, 0x6e, 0x6f, 0x72, 0x73, 0x74, 0x75, 0x76, 0x77, 0x78, 0x79, 0x7c, 0x7d, 0x7e, 0x7f):
        target = (pc + take(2 if opcode in (0x70, 0x71, 0x72, 0x73, 0x74, 0x75, 0x76, 0x77, 0x78, 0x79, 0x7c, 0x7d, 0x7e, 0x7f) else 1, signed=True)) & MASK
        condition = {0x60: 's.psw & 4', 0x61: '!(s.psw & 4)', 0x70: 's.psw & 4', 0x71: '!(s.psw & 4)', 0x62: 's.psw & 8', 0x63: '!(s.psw & 8)', 0x64: 's.psw & 1', 0x65: '!(s.psw & 1)', 0x66: 's.psw & 9', 0x67: '!(s.psw & 9)', 0x68: 's.psw & 2', 0x69: '!(s.psw & 2)', 0x6c: '((s.psw >> 1) ^ (s.psw >> 2)) & 1', 0x6d: '!(((s.psw >> 1) ^ (s.psw >> 2)) & 1)', 0x6e: '(s.psw & 1) || (((s.psw >> 1) ^ (s.psw >> 2)) & 1)', 0x6f: '!(s.psw & 1) && !(((s.psw >> 1) ^ (s.psw >> 2)) & 1)', 0x72: 's.psw & 8', 0x73: '!(s.psw & 8)', 0x74: 's.psw & 1', 0x75: '!(s.psw & 1)', 0x76: 's.psw & 9', 0x77: '!(s.psw & 9)', 0x78: 's.psw & 2', 0x79: '!(s.psw & 2)', 0x7c: '((s.psw >> 1) ^ (s.psw >> 2)) & 1', 0x7d: '!(((s.psw >> 1) ^ (s.psw >> 2)) & 1)', 0x7e: '(s.psw & 1) || (((s.psw >> 1) ^ (s.psw >> 2)) & 1)', 0x7f: '!(s.psw & 1) && !(((s.psw >> 1) ^ (s.psw >> 2)) & 1)'}[opcode]
        return cursor, '', (target, condition)
    if opcode in (0x58, 0x5a):
        sub = take()
        if opcode == 0x58 and sub in (0x98, 0xb8):
            src = cpp_address(take())
            length, mode = take(), take()
            count = f's.r[{length & 31}]' if length & 0x80 else str(length)
            if sub == 0xb8 and mode >> 5 == 3:
                return cursor, f's.search_bytes({src}, {count}, s.r[{mode & 31}]);'
            if sub == 0x98 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
                value = take() if mode == 0xf4 else mode - 0xe0
                return cursor, f's.search_bytes({src}, {count}, {value});'
            raise Unsupported('SCHCU.B value operand')
        if opcode == 0x5a and sub == 0x9a:
            src = cpp_address(take())
            length, value = take(), take()
            if length >= 0x80 and 0xe0 <= value <= 0xef:
                return cursor, f's.skip_matching_halves({src}, s.r[{length & 31}], {hx(value - 0xe0)});'
        if opcode == 0x5a and sub == 0x80:
            a, na = cpp_address(take()), take()
            b, nb = cpp_address(take()), take()
            if na < 0x80 and nb < 0x80:
                return cursor, f's.compare_half_strings({a}, {na}, {b}, {nb});'
            raise Unsupported('CMPC.H register length')
        if sub in (0x88, 0x89):
            def length():
                encoded = take()
                return f's.r[{encoded & 31}]' if encoded & 0x80 else str(encoded)

            src = cpp_address(take())
            src_len = length()
            dest = cpp_address(take())
            dest_len = length()
            descending = 'true' if sub == 0x89 else 'false'
            width = 'half' if opcode == 0x5a else 'byte'
            return cursor, f's.move_{width}_string({src}, {src_len}, {dest}, {dest_len}, {descending});'
    if opcode == 0x19:
        flags, mode = take(), take()
        if flags == 0xa0:
            src = cpp_address(mode)
            dest = take()
            if dest >> 5 == 4:
                return cursor, f'{{ const auto value = s.read16({src}); s.write8(s.r[{dest & 31}]++, value); }}'
        if flags == 0xc0 and mode >> 5 == 4:
            dest = cpp_address(take())
            return cursor, (f'{{ const auto value = s.read_half_postincrement({mode & 31}); '
                            f's.write8({dest}, value); }}')
    if opcode == 0x0a:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.set_half({mode & 31}, static_cast<std::int8_t>(s.r[{flags & 31}]));'
        if flags == 0xc0 and mode >> 5 == 6:
            src = indexed_address(mode, 1)
            dest = cpp_address(take())
            return cursor, f's.write16({dest}, static_cast<std::int8_t>(s.read8({src})));'
        if flags == 0xc0 and mode >> 5 == 4:
            dest = cpp_address(take())
            return cursor, (f'{{ const auto value = static_cast<std::int8_t>(s.read_byte_postincrement({mode & 31})); '
                            f's.write16({dest}, value); }}')
        if flags >> 5 == 1 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take(signed=True) if mode == 0xf4 else mode - 0xe0
            return cursor, f's.set_half({flags & 31}, {hx(value & 0xffff)});'
        if flags >> 5 == 3 and mode >> 5 == 6:
            src = indexed_address(mode, 1)
            return cursor, f's.set_half({flags & 31}, static_cast<std::int8_t>(s.read8({src})));'
        if flags == 0x80 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take(signed=True) if mode == 0xf4 else mode - 0xe0
            dest = cpp_address(take())
            return cursor, f's.write16({dest}, {hx(value & 0xffff)});'
        if flags >> 5 == 3 and mode >> 5 == 5:
            return cursor, f'{{ const auto value = s.read8(--s.r[{mode & 31}]); s.set_half({flags & 31}, static_cast<std::int8_t>(value)); }}'
        if flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, f's.set_half({flags & 31}, static_cast<std::int8_t>(s.read_byte_postincrement({mode & 31})));'
        if flags >> 5 == 1 and mode < 0x80:
            src = cpp_address(mode)
            return cursor, f's.set_half({flags & 31}, static_cast<std::int8_t>(s.read8({src})));'
    if opcode == 0x0b:
        flags, mode = take(), take()
        if flags >> 5 == 3 and mode >> 5 == 6:
            src = indexed_address(mode, 1)
            return cursor, f's.set_half({flags & 31}, s.read8({src}));'
        if flags == 0xc0 and mode >> 5 == 4:
            dest = cpp_address(take())
            return cursor, (f'{{ const auto value = s.read_byte_postincrement({mode & 31}); '
                            f's.write16({dest}, value); }}')
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.set_half({mode & 31}, static_cast<std::uint8_t>(s.r[{flags & 31}]));'
        if flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, f's.write16({dest}, static_cast<std::uint8_t>(s.r[{flags}]));'
        if flags == 0x80 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take() if mode == 0xf4 else mode - 0xe0
            dest = cpp_address(take())
            return cursor, f's.write16({dest}, {hx(value)});'
        if flags == 0xc0 and mode >> 5 == 6:
            base = cpp_address(take())
            dest = cpp_address(take())
            return cursor, f's.write16({dest}, s.read8({base} + s.r[{mode & 31}]));'
        if flags >> 5 == 1 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take() if mode == 0xf4 else mode - 0xe0
            return cursor, f's.set_half({flags & 31}, {hx(value)});'
        if flags >> 5 == 1 and mode < 0x80:
            src = cpp_address(mode)
            return cursor, f's.set_half({flags & 31}, s.read8({src}));'
        if flags == 0xa0 and mode < 0x80:
            src = cpp_address(mode)
            dest = take()
            if dest >> 5 == 4:
                return cursor, (f'{{ const auto value = s.read8({src}); '
                                f's.write16(s.r[{dest & 31}], value); s.r[{dest & 31}] += 2; }}')
        if flags == 0xa0 and 0xe0 <= mode <= 0xef:
            dest = take()
            if dest >> 5 == 4:
                return cursor, f's.write16(s.r[{dest & 31}], {hx(mode - 0xe0)}); s.r[{dest & 31}] += 2;'
        if flags == 0xe0 and mode >> 5 == 4:
            dest = take()
            if dest >> 5 == 4:
                return cursor, f's.copy_byte_to_half_postincrement({mode & 31}, {dest & 31});'
        if flags == 0x80:
            src = cpp_address(mode)
            dest = cpp_address(take())
            return cursor, f's.write16({dest}, s.read8({src}));'
        if flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, f's.load_postincrement_zero_half({mode & 31}, {flags & 31});'
    if opcode == 0xb7:
        flags, mode = take(), take()
        if flags == 0x80 and 0xe0 <= mode <= 0xef:
            dest = cpp_address(take())
            return cursor, f's.toggle_bit_at({dest}, {mode - 0xe0});'
    if opcode in (0x87, 0x97, 0xa7):
        flags, mode = take(), take()
        if opcode == 0x97 and flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            reg, bit = flags & 31, mode - 0xe0
            return cursor, f's.test_bit(s.r[{reg}], {bit}); s.r[{reg}] |= {hx(1 << bit)};'
        if opcode == 0x87 and flags <= 0x1f and mode < 0x80:
            src = cpp_address(mode)
            return cursor, f's.test_bit(s.read32({src}), s.r[{flags}] & 31u);'
        if opcode == 0x97 and flags >> 5 == 2 and mode >> 5 == 3:
            dest = mode & 31
            return cursor, (f'{{ const auto bit = s.r[{flags & 31}] & 31u; '
                            f's.test_bit(s.r[{dest}], bit); s.r[{dest}] |= 1u << bit; }}')
        if opcode == 0x87 and flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.test_bit(s.r[{mode & 31}], s.r[{flags & 31}] & 31u);'
        if opcode == 0x87 and flags >> 5 == 1 and mode == 0xf4:
            bit = take(4) & 31
            return cursor, f's.test_bit(s.r[{flags & 31}], {bit}u);'
        if opcode == 0x87 and flags == 0xa0 and 0xe0 <= mode <= 0xef:
            dest_mode = take()
            if dest_mode < 0x60:
                pointer = cpp_address(dest_mode)
                offset = hx(take((1, 2, 4)[dest_mode >> 5], signed=True) & 0xffffffff)
                return cursor, f's.test_bit(s.read32(s.read32({pointer}) + {offset}), {mode - 0xe0});'
        if opcode == 0x87 and flags >> 5 == 2 and mode >> 5 == 6:
            src = indexed_address(mode, 4)
            return cursor, f's.test_bit(s.read32({src}), s.r[{flags & 31}] & 31u);'
        if opcode in (0x97, 0xa7) and flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            set_value = 'true' if opcode == 0x97 else 'false'
            return cursor, f's.set_bit_at({dest}, s.r[{flags}], {set_value});'
        if opcode == 0xa7 and flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            reg, bit = flags & 31, mode - 0xe0
            return cursor, f's.test_bit(s.r[{reg}], {bit}); s.r[{reg}] &= ~{hx(1 << bit)};'
        if opcode == 0x87 and flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            return cursor, f's.test_bit(s.r[{flags & 31}], {mode - 0xe0});'
        if flags == 0x80 and 0xe0 <= mode <= 0xef:
            dest = cpp_address(take())
            if opcode == 0x97:
                return cursor, f's.set_bit_at({dest}, {mode - 0xe0});'
            if opcode == 0xa7:
                return cursor, f's.set_bit_at({dest}, {mode - 0xe0}, false);'
            return cursor, f's.test_bit(s.read32({dest}), {mode - 0xe0});'
    if opcode in (0xf0, 0xf2, 0xf4):
        src = cpp_address(take())
        test, width = {0xf0: ('byte', 8), 0xf2: ('half', 16), 0xf4: ('word', 32)}[opcode]
        return cursor, f's.test_{test}(s.read{width}({src}));'
    if opcode == 0x51:
        flags, mode = take(), take()
        if flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            return cursor, f's.remainder_unsigned_byte({flags & 31}, {mode - 0xe0});'
    if opcode == 0xa4:
        flags, mode = take(), take()
        if flags == 0x80 and mode == 0xf4:
            value = take(4)
            dest = cpp_address(take())
            return cursor, f's.and_word_at({dest}, {hx(value)});'
        if flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, f's.and_word({flags & 31}, s.read_word_postincrement({mode & 31}));'
        if flags >> 5 == 3 and mode >> 5 == 6:
            base = cpp_address(take())
            return cursor, f's.and_word({flags & 31}, s.read32({base} + 4u * s.r[{mode & 31}]));'
        if flags >> 5 == 1 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take(4) if mode == 0xf4 else mode - 0xe0
            return cursor, f's.and_word({flags & 31}, {hx(value)});'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.and_word({mode & 31}, s.r[{flags & 31}]);'
    if opcode == 0x8a:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 4:
            reg = mode & 31
            return cursor, (f'{{ const auto addr = s.r[{reg}]; s.r[{reg}] += 2; '
                            f's.or_half_at(addr, s.r[{flags & 31}]); }}')
        if flags == 0xc0 and mode >> 5 == 4:
            reg = mode & 31
            dest = cpp_address(take())
            return cursor, (f'{{ const auto value = s.read16(s.r[{reg}]); s.r[{reg}] += 2; '
                            f's.or_half_at({dest}, value); }}')
        if flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, f's.or_half_at({dest}, s.r[{flags}]);'
        if flags >> 5 == 1 and mode < 0x80:
            src = cpp_address(mode)
            return cursor, f's.or_half({flags & 31}, s.read16({src}));'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.or_half({mode & 31}, s.r[{flags & 31}]);'
        if flags == 0x80 and mode < 0x80:
            src = cpp_address(mode)
            dest = cpp_address(take())
            return cursor, f's.or_half_at({dest}, s.read16({src}));'
        if mode == 0xf4 or 0xe0 <= mode <= 0xef:
            value = take(2) if mode == 0xf4 else mode - 0xe0
            if flags >> 5 == 1:
                return cursor, f's.or_half({flags & 31}, {hx(value)});'
            if flags == 0x80:
                dest = cpp_address(take())
                return cursor, f's.or_half_at({dest}, {hx(value)});'
    if opcode == 0xa2:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.and_half({mode & 31}, s.r[{flags & 31}]);'
        if flags == 0x80 and mode == 0xf4:
            value = take(2)
            dest = cpp_address(take())
            return cursor, f's.and_half_at({dest}, {hx(value)});'
        if flags >> 5 == 1 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take(2) if mode == 0xf4 else mode - 0xe0
            return cursor, f's.and_half({flags & 31}, {hx(value)});'
    if opcode in (0x0d, 0x1b):
        flags, mode = take(), take()
        if flags >> 5 == 1:
            width = 1 if opcode == 0x0d else 2
            if mode == 0xf4 or 0xe0 <= mode <= 0xef:
                value = hx(take(width) if mode == 0xf4 else mode - 0xe0)
            else:
                value = f's.read{width * 8}({cpp_address(mode)})'
            reg = flags & 31
            if opcode == 0x0d:
                return cursor, f's.r[{reg}] = {value};'
            return cursor, f's.set_half({reg}, {value});'
        if opcode == 0x0d and flags == 0x80 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take() if mode == 0xf4 else mode - 0xe0
            dest = cpp_address(take())
            return cursor, f's.write32({dest}, {hx(value)});'
        if opcode == 0x0d and flags == 0xc0 and mode >> 5 == 6:
            base = cpp_address(take())
            dest = cpp_address(take())
            return cursor, f's.write32({dest}, s.read8({base} + s.r[{mode & 31}]));'
        if opcode == 0x0d and flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.r[{mode & 31}] = static_cast<std::uint8_t>(s.r[{flags & 31}]);'
        if opcode == 0x0d and flags >> 5 == 3 and mode >> 5 == 6:
            base = cpp_address(take())
            return cursor, f's.r[{flags & 31}] = s.read8({base} + s.r[{mode & 31}]);'
        if opcode == 0x0d and flags >> 5 == 3 and mode < 0x60:
            pointer = cpp_address(mode)
            offset = hx(take((1, 2, 4)[mode >> 5], signed=True) & 0xffffffff)
            return cursor, f's.r[{flags & 31}] = s.read8(s.read32({pointer}) + {offset});'
        if opcode == 0x0d and flags >> 5 == 3 and mode >> 5 == 5:
            reg = mode & 31
            return cursor, f'{{ const auto value = s.read8(--s.r[{reg}]); s.r[{flags & 31}] = value; }}'
        if opcode == 0x0d and flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, f's.r[{flags & 31}] = s.read_byte_postincrement({mode & 31});'
        if opcode == 0x1b and flags >> 5 == 3 and mode >> 5 == 6:
            src = indexed_address(mode, 2)
            return cursor, f's.set_half({flags & 31}, s.read16({src}));'
        if opcode == 0x1b and flags >> 5 == 3 and mode >> 5 == 5:
            reg = mode & 31
            return cursor, f'{{ s.r[{reg}] -= 2; const auto value = s.read16(s.r[{reg}]); s.set_half({flags & 31}, value); }}'
        if opcode == 0x1b and flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, f's.load_postincrement_mov_half({mode & 31}, {flags & 31});'
        if opcode == 0x1b and flags >> 5 == 2 and mode < 0x20:
            pointer = cpp_address(mode)
            offset = hx(take(signed=True) & 0xffffffff)
            return cursor, f's.write16(s.read32({pointer}) + {offset}, s.r[{flags & 31}]);'
        if opcode == 0x1b and flags >> 5 == 2 and mode >> 5 == 6:
            dest = indexed_address(mode, 2)
            return cursor, f's.write16({dest}, s.r[{flags & 31}]);'
        if opcode == 0x1b and flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.set_half({mode & 31}, s.r[{flags & 31}]);'
        if opcode == 0x1b and flags >> 5 == 2 and mode >> 5 == 4:
            dest = mode & 31
            return cursor, f's.store_postincrement_half({flags & 31}, {dest});'
        if opcode == 0x1b and flags >> 5 == 2 and mode >> 5 == 5:
            return cursor, f's.store_predecrement_half({flags & 31}, {mode & 31});'
        if opcode == 0x1b and flags == 0xe0 and mode >> 5 == 4:
            dest = take()
            if dest >> 5 == 4:
                return cursor, (f'{{ const auto value = s.read_half_postincrement({mode & 31}); '
                                f's.write16(s.r[{dest & 31}], value); s.r[{dest & 31}] += 2; }}')
            if dest >> 5 == 6:
                address_expr = indexed_address(dest, 2)
                return cursor, (f'{{ const auto value = s.read_half_postincrement({mode & 31}); '
                                f's.write16({address_expr}, value); }}')
        if opcode == 0x1b and flags == 0xc0 and mode >> 5 == 5:
            dest = cpp_address(take())
            return cursor, (f'{{ s.r[{mode & 31}] -= 2; const auto value = s.read16(s.r[{mode & 31}]); '
                            f's.write16({dest}, value); }}')
        if opcode == 0x1b and flags == 0xc0 and mode >> 5 == 4:
            dest = cpp_address(take())
            return cursor, (f'{{ const auto value = s.read_half_postincrement({mode & 31}); '
                            f's.write16({dest}, value); }}')
        if opcode == 0x1b and flags >> 5 == 3 and mode < 0x20:
            pointer = cpp_address(mode)
            offset = hx(take(signed=True) & 0xffffffff)
            return cursor, f's.set_half({flags & 31}, s.read16(s.read32({pointer}) + {offset}));'
        if opcode == 0x1b and flags == 0xc0 and mode >> 5 == 6:
            base = cpp_address(take())
            dest = cpp_address(take())
            return cursor, f's.write16({dest}, s.read16({base} + 2u * s.r[{mode & 31}]));'
        if opcode == 0x1b and flags == 0xa0 and mode < 0x80:
            src = cpp_address(mode)
            dest = take()
            if dest >> 5 == 4:
                return cursor, (f'{{ const auto value = s.read16({src}); '
                                f's.write16(s.r[{dest & 31}], value); s.r[{dest & 31}] += 2; }}')
        if opcode == 0x1b and flags == 0xa0 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take(2) if mode == 0xf4 else mode - 0xe0
            dest = take()
            if dest < 0x60:
                pointer = cpp_address(dest)
                offset = hx(take((1, 2, 4)[dest >> 5], signed=True) & 0xffffffff)
                return cursor, f's.write16(s.read32({pointer}) + {offset}, {hx(value)});'
            if dest >> 5 == 6:
                address_expr = indexed_address(dest, 2)
                return cursor, f's.write16({address_expr}, {hx(value)});'
            if dest >> 5 == 5:
                return cursor, f's.r[{dest & 31}] -= 2; s.write16(s.r[{dest & 31}], {hx(value)});'
            if dest >> 5 == 4:
                return cursor, (f's.write16(s.r[{dest & 31}], {hx(value)}); '
                                f's.r[{dest & 31}] += 2;')
        if opcode == 0x1b and flags == 0x80:
            src = None
            if mode == 0xf4 or 0xe0 <= mode <= 0xef:
                src = hx(take(2) if mode == 0xf4 else mode - 0xe0)
            if src is None:
                src = f's.read16({cpp_address(mode)})'
            dest = cpp_address(take())
            return cursor, f's.write16({dest}, {src});'
        if opcode == 0x1b and flags <= 0x1f:
            dest = cpp_address(mode)
            return cursor, f's.write16({dest}, s.r[{flags}]);'
    if opcode in (0xb2, 0xab, 0xba):
        flags, mode = take(), take()
        reg = flags & 31
        if opcode == 0xb2 and flags == 0x80 and mode == 0xf4:
            value = take(2)
            dest = cpp_address(take())
            return cursor, f's.xor_half_at({dest}, {hx(value)});'
        if opcode == 0xba and flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, (f'{{ const auto value = s.read_half_postincrement({mode & 31}); '
                            f's.compare_half({reg}, value); }}')
        if opcode == 0xba and flags <= 0x1f:
            if mode == 0xf4 or 0xe0 <= mode <= 0xef:
                value = take(2) if mode == 0xf4 else mode - 0xe0
                return cursor, f's.compare_half_values({hx(value)}, s.r[{flags}]);'
            dest = cpp_address(mode)
            return cursor, f's.compare_half_values(s.read16({dest}), s.r[{flags}]);'
        if opcode == 0xba and flags == 0x80:
            src = (hx(take(2)) if mode == 0xf4 else hx(mode - 0xe0) if 0xe0 <= mode <= 0xef
                   else f's.read16({cpp_address(mode)})')
            dest = cpp_address(take())
            return cursor, f's.compare_half_values(s.read16({dest}), {src});'
        if opcode == 0xba and flags == 0xc0 and mode >> 5 == 6:
            src = indexed_address(mode, 2)
            dest = cpp_address(take())
            return cursor, f's.compare_half_values(s.read16({dest}), s.read16({src}));'
        if opcode == 0xba and flags == 0xc0 and mode >> 5 == 4:
            dest = cpp_address(take())
            return cursor, (f'{{ const auto value = s.read_half_postincrement({mode & 31}); '
                            f's.compare_half_values(s.read16({dest}), value); }}')
        if opcode == 0xba and flags >> 5 == 1:
            if mode == 0xf4:
                value = take(2)
                return cursor, f's.compare_half({reg}, {hx(value)});'
            if 0xe0 <= mode <= 0xef:
                return cursor, f's.compare_half({reg}, {hx(mode - 0xe0)});'
            src = cpp_address(mode)
            return cursor, f's.compare_half_values(s.r[{reg}], s.read16({src}));'
        if opcode in (0xb2, 0xba) and flags >> 5 == 2 and mode >> 5 == 3:
            if opcode == 0xb2:
                return cursor, f's.xor_half({mode & 31}, s.r[{reg}]);'
            return cursor, f's.compare_half({mode & 31}, s.r[{reg}]);'
        if opcode == 0xb2 and flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, f's.xor_half_postincrement({reg}, {mode & 31});'
        if opcode == 0xab and flags >> 5 == 1 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            count = take(signed=True) if mode == 0xf4 else mode - 0xe0
            return cursor, f's.shift_half({reg}, {count});'
        if flags >> 5 == 1 and mode == 0xf4:
            if opcode == 0xb2:
                value = take(2)
                return cursor, f's.xor_half({reg}, {hx(value)});'
    if opcode == 0xcd:
        return cursor, '/* nop */'
    if opcode == 0x3a:
        flags = take()
        if flags >> 5 == 1:
            mode = take()
            if 0xe0 <= mode <= 0xef:
                return cursor, f's.not_half({flags & 31}, {mode - 0xe0});'
        if flags >> 5 == 2:
            mode = take()
            if mode >> 5 == 3:
                return cursor, f's.not_half({mode & 31}, s.r[{flags & 31}]);'
        if flags == 0x80:
            mode = take()
            if 0xe0 <= mode <= 0xef:
                dest = cpp_address(take())
                return cursor, f's.not_half_at({dest}, {hx(mode - 0xe0)});'
        if flags <= 0x1f:
            dest = cpp_address(take())
            return cursor, f's.not_half_at({dest}, s.r[{flags}]);'
    if opcode == 0x39:
        flags = take()
        if flags >> 5 == 1:
            mode = take()
            if mode < 0x80:
                src = cpp_address(mode)
                return cursor, f's.negate_byte({flags & 31}, s.read8({src}));'
            if 0xe0 <= mode <= 0xef:
                return cursor, f's.negate_byte({flags & 31}, {hx(mode - 0xe0)});'
        if flags >> 5 == 2:
            mode = take()
            if mode >> 5 == 3:
                return cursor, f's.negate_byte({mode & 31}, s.r[{flags & 31}]);'
        if flags <= 0x1f:
            dest = cpp_address(take())
            return cursor, f's.negate_byte_at({dest}, s.r[{flags}]);'
        if flags == 0x80:
            mode = take()
            if 0xe0 <= mode <= 0xef:
                dest = cpp_address(take())
                return cursor, f's.negate_byte_at({dest}, {hx(mode - 0xe0)});'
    if opcode == 0x3b:
        flags, mode = take(), take()
        if flags >> 5 == 1 and mode < 0x80:
            src = cpp_address(mode)
            return cursor, f's.negate_half({flags & 31}, s.read16({src}));'
        if flags == 0x80 and mode < 0x80:
            src = cpp_address(mode)
            dest = cpp_address(take())
            return cursor, f's.negate_half_at({dest}, s.read16({src}));'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.negate_half({mode & 31}, s.r[{flags & 31}]);'
        if flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, f's.negate_half_at({dest}, s.r[{flags}]);'
    if opcode == 0x3d:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.negate_word({mode & 31}, s.r[{flags & 31}]);'
        if flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            return cursor, f's.negate_word({flags & 31}, {hx(mode - 0xe0)});'
    if opcode == 0x3c:
        flags, mode = take(), take()
        if flags == 0x80 and 0xe0 <= mode <= 0xef:
            dest = cpp_address(take())
            return cursor, f's.not_word_at({dest}, {mode - 0xe0});'
        if flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, f's.not_word_at({dest}, s.r[{flags}]);'
        if flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            return cursor, f's.not_word({flags & 31}, {mode - 0xe0});'
        if flags >> 5 == 2 and mode >> 5 == 4:
            return cursor, f's.not_word_postincrement({flags & 31}, {mode & 31});'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.not_word({mode & 31}, s.r[{flags & 31}]);'
    if opcode == 0x38:
        flags = take()
        if flags == 0xa0:
            mode = take()
            if 0xe0 <= mode <= 0xef:
                dest = take()
                if dest >> 5 == 4:
                    return cursor, f's.not_byte_at(s.r[{dest & 31}]++, {hx(mode - 0xe0)});'
                if dest >> 5 == 5:
                    return cursor, f's.not_byte_at(--s.r[{dest & 31}], {hx(mode - 0xe0)});'
                if dest >> 5 == 6:
                    address = indexed_address(dest, 1)
                    return cursor, f's.not_byte_at({address}, {hx(mode - 0xe0)});'
        if flags == 0x80:
            mode = take()
            if mode == 0xf4 or 0xe0 <= mode <= 0xef:
                value = take() if mode == 0xf4 else mode - 0xe0
                dest = cpp_address(take())
                return cursor, f's.not_byte_at({dest}, {hx(value)});'
        if flags >> 5 == 2:
            mode = take()
            if mode >> 5 == 3:
                return cursor, f's.logic_byte({mode & 31}, ~s.r[{flags & 31}]);'
        if flags <= 0x1f:
            dest = cpp_address(take())
            return cursor, f's.not_byte_at({dest}, s.r[{flags}]);'
        if flags >> 5 == 1:
            mode = take()
            if 0xe0 <= mode <= 0xef:
                return cursor, f's.logic_byte({flags & 31}, {hx(0xff ^ (mode - 0xe0))});'
            source = cpp_address(mode)
            return cursor, f's.logic_byte({flags & 31}, ~s.read8({source}));'
    if opcode == 0x41:
        flags, mode = take(), take()
        if flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, (f'{{ const auto addr = {dest}; const auto value = s.read8(addr); '
                            f's.write8(addr, s.r[{flags}]); s.set_byte({flags}, value); }}')
    if opcode == 0x43:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            src, dst = flags & 31, mode & 31
            return cursor, (f'{{ const auto value = s.r[{src}]; s.set_half({src}, s.r[{dst}]); '
                            f's.set_half({dst}, value); }}')
        if flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, (f'{{ const auto addr = {dest}; const auto value = s.r[{flags}]; '
                            f's.set_half({flags}, s.read16(addr)); s.write16(addr, value); }}')
    if opcode == 0x45:
        flags = take()
        if flags >> 5 == 2:
            mode = take()
            if mode >> 5 == 3:
                return cursor, f'std::swap(s.r[{flags & 31}], s.r[{mode & 31}]);'
        if flags <= 0x1f:
            dest = cpp_address(take())
            return cursor, f's.exchange_word_at({flags}, {dest});'
    if opcode == 0x47:
        flags, cond = take(), take()
        if cond in (0xe4, 0xe5, 0xe7, 0xe8, 0xe9, 0xea, 0xeb):
            value = {0xe4: 's.psw & 1u', 0xe5: '!(s.psw & 1u)', 0xe7: '!(s.psw & 9u)', 0xe8: '(s.psw >> 1) & 1u', 0xe9: '!(s.psw & 2u)', 0xea: '1u', 0xeb: '0u'}[cond]
            if flags >> 5 == 1:
                return cursor, f's.set_byte({flags & 31}, {value});'
            mode = take()
            if flags == 0x80:
                dest = cpp_address(mode)
            elif flags == 0xa0 and mode >> 5 == 6:
                dest = indexed_address(mode, 1)
            elif flags == 0xa0 and mode < 0x60:
                pointer = cpp_address(mode)
                offset = hx(take((1, 2, 4)[mode >> 5], signed=True) & 0xffffffff)
                dest = f's.read32({pointer}) + {offset}'
            else:
                raise Unsupported('SETF destination mode')
            return cursor, f's.write8({dest}, {value});'
    if opcode == 0xac:
        flags, mode = take(), take()
        if flags >> 5 == 1 and mode == 0xf4:
            value = take(4)
            return cursor, f's.subtract_word({flags & 31}, {hx(value)});'
        if flags >> 5 == 1 and mode < 0x80:
            src = cpp_address(mode)
            return cursor, f's.subtract_word({flags & 31}, s.read32({src}));'
        if flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, (f'{{ const auto dest = {dest}; const auto value = s.read32(dest); '
                            f's.compare_word(value, s.r[{flags}]); s.write32(dest, value - s.r[{flags}]); }}')
        if flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            return cursor, f's.subtract_word({flags & 31}, {mode - 0xe0});'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.subtract_word({mode & 31}, s.r[{flags & 31}]);'
    if opcode == 0x0c:
        flags, mode = take(), take()
        if flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, f's.r[{flags & 31}] = static_cast<std::int8_t>(s.read_byte_postincrement({mode & 31}));'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.r[{mode & 31}] = static_cast<std::int8_t>(s.r[{flags & 31}]);'
        if flags >> 5 == 1 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take(signed=True) if mode == 0xf4 else mode - 0xe0
            return cursor, f's.r[{flags & 31}] = {hx(value & 0xffffffff)};'
        if flags >> 5 == 1 and mode < 0x80:
            src = cpp_address(mode)
            return cursor, f's.r[{flags & 31}] = static_cast<std::int8_t>(s.read8({src}));'
    if opcode == 0xaa:
        flags, mode = take(), take()
        if flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            return cursor, f's.subtract_half({flags & 31}, {mode - 0xe0});'
        if flags >> 5 == 3 and mode >> 5 == 6:
            src = indexed_address(mode, 2)
            return cursor, f's.subtract_half({flags & 31}, s.read16({src}));'
        if flags == 0x80 and mode == 0xf4:
            value = take(2)
            dest = cpp_address(take())
            return cursor, f's.subtract_half_at({dest}, {hx(value)});'
        if flags == 0x80 and 0xe0 <= mode <= 0xef:
            dest = cpp_address(take())
            return cursor, f's.subtract_half_at({dest}, {mode - 0xe0});'
        if flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, f's.subtract_half_at({dest}, s.r[{flags}]);'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.subtract_half({mode & 31}, s.r[{flags & 31}]);'
        if flags >> 5 == 1 and mode == 0xf4:
            value = take(2)
            return cursor, f's.subtract_half({flags & 31}, {hx(value)});'
        if flags >> 5 == 1 and (mode < 0x80 or mode == 0xf3):
            src = cpp_address(mode)
            return cursor, f's.subtract_half({flags & 31}, s.read16({src}));'
    if opcode == 0xa8:
        flags, mode = take(), take()
        if flags == 0x80 and mode < 0x80:
            source = cpp_address(mode)
            dest = cpp_address(take())
            return cursor, f's.subtract_byte_at({dest}, s.read8({source}));'
        if flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, (f'{{ const auto value = s.read_byte_postincrement({mode & 31}); '
                            f's.subtract_byte({flags & 31}, value); }}')
        if flags >> 5 == 1 and mode == 0xf4:
            value = take()
            return cursor, f's.subtract_byte({flags & 31}, {hx(value)});'
        if flags == 0x80 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take() if mode == 0xf4 else mode - 0xe0
            dest = cpp_address(take())
            return cursor, f's.subtract_byte_at({dest}, {value});'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.subtract_byte({mode & 31}, s.r[{flags & 31}]);'
        if flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            return cursor, f's.subtract_byte({flags & 31}, {mode - 0xe0});'
        if flags >> 5 == 1 and mode < 0x80:
            src = cpp_address(mode)
            return cursor, f's.subtract_byte({flags & 31}, s.read8({src}));'
    if opcode == 0xb8:
        flags, mode = take(), take()
        if flags == 0xc0 and mode < 0x60:
            pointer = cpp_address(mode)
            offset = hx(take((1, 2, 4)[mode >> 5], signed=True) & MASK)
            dest = cpp_address(take())
            return cursor, f's.compare_byte(s.read8({dest}), s.read8(s.read32({pointer}) + {offset}));'
        if flags == 0xc0 and mode >> 5 == 6:
            src = indexed_address(mode, 1)
            dest = cpp_address(take())
            return cursor, f's.compare_byte(s.read8({dest}), s.read8({src}));'
        if flags == 0xa0 and 0xe0 <= mode <= 0xef and rom[rom_offset(cursor)] >> 5 == 6:
            dest = indexed_address(take(), 1)
            return cursor, f's.compare_byte(s.read8({dest}), {mode - 0xe0});'
        if flags == 0xa0 and 0xe0 <= mode <= 0xef and rom[rom_offset(cursor)] < 0x60:
            indirect = take()
            ptr = cpp_address(indirect)
            disp = take((1, 2, 4)[indirect >> 5], signed=True)
            return cursor, f's.compare_byte(s.read8(s.read32({ptr}) + {hx(disp & MASK)}), {mode - 0xe0});'
        if flags == 0xa0 and mode < 0x80:
            src = cpp_address(mode)
            indirect = take()
            if indirect < 0x60:
                ptr = cpp_address(indirect)
                disp = take((1, 2, 4)[indirect >> 5], signed=True)
                return cursor, f's.compare_byte(s.read8(s.read32({ptr}) + {hx(disp & MASK)}), s.read8({src}));'
        if flags >> 5 == 3 and mode >> 5 == 5:
            return cursor, (f'{{ const auto value = s.read8(--s.r[{mode & 31}]); '
                            f's.compare_byte(s.r[{flags & 31}], value); }}')
        if flags == 0xa0 and mode == 0xf4:
            value, dest = take(), take()
            if dest >> 5 == 5:
                return cursor, f's.compare_byte(s.read8(--s.r[{dest & 31}]), {hx(value)});'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.compare_byte(s.r[{mode & 31}], s.r[{flags & 31}]);'
        if flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, f's.compare_byte(s.read8({dest}), s.r[{flags}]);'
        if flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, (f'{{ const auto value = s.read_byte_postincrement({mode & 31}); '
                            f's.compare_byte(s.r[{flags & 31}], value); }}')
        if flags == 0x80 or flags >> 5 == 1:
            if mode == 0xf4 or 0xe0 <= mode <= 0xef:
                src = hx(take() if mode == 0xf4 else mode - 0xe0)
            else:
                src = f's.read8({cpp_address(mode)})'
            if flags == 0x80:
                dest_mode = take()
                if dest_mode == 0xf4 or 0xe0 <= dest_mode <= 0xef:
                    dest = hx(take() if dest_mode == 0xf4 else dest_mode - 0xe0)
                else:
                    dest = f's.read8({cpp_address(dest_mode)})'
            else:
                dest = f's.r[{flags & 31}]'
            return cursor, f's.compare_byte({dest}, {src});'
    if opcode == 0xbc:
        flags, mode = take(), take()
        if flags <= 0x1f and mode < 0x80:
            src = cpp_address(mode)
            return cursor, f's.compare_word(s.read32({src}), s.r[{flags}]);'
        if flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            return cursor, f's.compare_word(s.r[{flags & 31}], {mode - 0xe0});'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.compare_word(s.r[{mode & 31}], s.r[{flags & 31}]);'
        if flags >> 5 == 1 and mode < 0x80:
            src = cpp_address(mode)
            return cursor, f's.compare_word(s.r[{flags & 31}], s.read32({src}));'
        if flags >> 5 == 2 and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, f's.compare_word(s.read32({dest}), s.r[{flags & 31}]);'
        if mode == 0xf4 and (flags == 0x80 or flags >> 5 == 1):
            source = take(4)
            dest = f's.read32({cpp_address(take())})' if flags == 0x80 else f's.r[{flags & 31}]'
            return cursor, f's.compare_word({dest}, {hx(source)});'
    if opcode in (0x8c, 0x95, 0x2c):
        flags, mode = take(), take()
        helper = {0x8c: 'or_word', 0x95: 'multiply_unsigned_word', 0x2c: 'reverse_word_bytes'}[opcode]
        if opcode == 0x8c and flags >> 5 == 2 and mode >> 5 == 4:
            return cursor, f's.or_word_postincrement({flags & 31}, {mode & 31});'
        if opcode == 0x8c and flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, (f'{{ const auto value = s.read_word_postincrement({mode & 31}); '
                            f's.or_word({flags & 31}, value); }}')
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.{helper}({mode & 31}, s.r[{flags & 31}]);'
        if opcode == 0x2c and flags >> 5 == 2 and mode >> 5 == 4:
            return cursor, f's.store_reversed_word({flags & 31}, {mode & 31});'
        if opcode == 0x95 and flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            return cursor, f's.{helper}({flags & 31}, {hx(mode - 0xe0)});'
    if opcode in (0x89, 0x8b, 0x8d, 0x99, 0x9d):
        flags, mode = take(), take()
        if opcode == 0x8b and flags == 0xa0 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            count = take(signed=True) if mode == 0xf4 else mode - 0xe0
            indexed = take()
            if indexed >> 5 == 6:
                dest = indexed_address(indexed, 2)
                return cursor, (f'{{ const auto dest = {dest}; '
                                f's.write16(dest, s.rotate_half_value(s.read16(dest), {count})); }}')
        if flags >> 5 == 1 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            count = take(signed=True) if mode == 0xf4 else mode - 0xe0
            if opcode == 0x89:
                return cursor, f's.rotate_byte({flags & 31}, {count});'
            if opcode == 0x99:
                return cursor, f's.rotate_byte_through_carry({flags & 31}, {count});'
            if opcode == 0x8b:
                return cursor, f's.rotate_half({flags & 31}, {count});'
            through = 'true' if opcode == 0x9d else 'false'
            return cursor, f's.rotate_word({flags & 31}, {count}, {through});'
    if opcode == 0xd0:
        dest = cpp_address(take())
        return cursor, f's.decrement_byte_at({dest});'
    if opcode == 0xd1:
        mode = take()
        if mode < 0x60:
            pointer = cpp_address(mode)
            offset = hx(take((1, 2, 4)[mode >> 5], signed=True) & 0xffffffff)
            return cursor, f's.decrement_byte_at(s.read32({pointer}) + {offset});'
        if mode >> 5 == 6:
            dest = indexed_address(mode, 1)
            return cursor, f's.decrement_byte_at({dest});'
        if mode >> 5 == 5:
            return cursor, f's.decrement_byte_at(--s.r[{mode & 31}]);'
        if mode >> 5 == 3:
            return cursor, f's.subtract_byte({mode & 31}, 1);'
    if opcode == 0xd2:
        dest = cpp_address(take())
        return cursor, f's.subtract_half_at({dest}, 1);'
    if opcode == 0xd3:
        mode = take()
        if mode >> 5 == 3:
            return cursor, f's.subtract_half({mode & 31}, 1);'
    if opcode == 0xd5:
        mode = take()
        if mode >> 5 == 3:
            return cursor, f's.subtract_word({mode & 31}, 1);'
    if opcode == 0xd8:
        dest = cpp_address(take())
        return cursor, f's.increment_byte_at({dest});'
    if opcode == 0xf2:
        src = cpp_address(take())
        return cursor, f's.test_half(s.read16({src}));'
    if opcode == 0xf3:
        mode = take()
        if mode < 0x60:
            pointer = cpp_address(mode)
            offset = hx(take((1, 2, 4)[mode >> 5], signed=True) & 0xffffffff)
            return cursor, f's.test_half(s.read16(s.read32({pointer}) + {offset}));'
        if mode >> 5 == 5:
            reg = mode & 31
            return cursor, f's.r[{reg}] -= 2; s.test_half(s.read16(s.r[{reg}]));'
        if mode >> 5 == 3:
            return cursor, f's.test_half(s.r[{mode & 31}]);'
    if opcode == 0xdb:
        mode = take()
        if mode >> 5 == 6:
            dest = indexed_address(mode, 2)
            return cursor, f's.increment_half_at({dest});'
        if mode < 0x60:
            pointer = cpp_address(mode)
            offset = hx(take((1, 2, 4)[mode >> 5], signed=True) & 0xffffffff)
            return cursor, f's.increment_half_at(s.read32({pointer}) + {offset});'
        if mode >> 5 == 4:
            return cursor, f's.increment_half_at(s.r[{mode & 31}]); s.r[{mode & 31}] += 2;'
        if mode >> 5 == 3:
            return cursor, f's.add_half({mode & 31}, 1);'
    if opcode == 0xda:
        dest = cpp_address(take())
        return cursor, f's.increment_half_at({dest});'
    if opcode == 0xf5:
        mode = take()
        if mode >> 5 == 3:
            return cursor, f's.test_word(s.r[{mode & 31}]);'
    if opcode == 0xf1:
        mode = take()
        if mode < 0x60:
            pointer = cpp_address(mode)
            offset = hx(take((1, 2, 4)[mode >> 5], signed=True) & 0xffffffff)
            return cursor, f's.test_byte(s.read8(s.read32({pointer}) + {offset}));'
        if mode >> 5 == 5:
            return cursor, f's.test_byte(s.read8(--s.r[{mode & 31}]));'
        if mode >> 5 == 6:
            addr = indexed_address(mode, 1)
            return cursor, f's.test_byte(s.read8({addr}));'
        if mode >> 5 == 4:
            return cursor, f's.test_byte(s.read_byte_postincrement({mode & 31}));'
        if mode >> 5 == 3:
            return cursor, f's.test_byte(s.r[{mode & 31}]);'
    if opcode == 0xdc:
        dest = cpp_address(take())
        checkpoint = ('if (s.stop_at_settings_checkpoint) return "settings checkpoint"; '
                      if pc == 0x130178 else '')
        return cursor, checkpoint + f's.add_word_at({dest}, 1);'
    if opcode == 0xdd:
        mode = take()
        if mode >> 5 == 3:
            return cursor, f's.add_word({mode & 31}, 1);'
    if opcode == 0xd9:
        mode = take()
        if mode >> 5 == 6:
            addr = indexed_address(mode, 1)
            return cursor, f's.increment_byte_at({addr});'
        if mode >> 5 == 3:
            return cursor, f's.add_byte({mode & 31}, 1);'
    if opcode in (0xa9, 0xad):
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            width = 'byte' if opcode == 0xa9 else 'word'
            return cursor, f's.shift_{width}({mode & 31}, static_cast<std::int8_t>(s.r[{flags & 31}]));'
        if opcode == 0xa9 and flags == 0x80 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            count = take(signed=True) if mode == 0xf4 else mode - 0xe0
            dest = cpp_address(take())
            return cursor, (f'{{ const auto dest = {dest}; '
                            f's.write8(dest, s.shift_byte_value(s.read8(dest), {count})); }}')
        if flags >> 5 == 1 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            count = take(signed=True) if mode == 0xf4 else mode - 0xe0
            width = 'byte' if opcode == 0xa9 else 'word'
            return cursor, f's.shift_{width}({flags & 31}, {count});'
    if opcode == 0xbd:
        flags, mode = take(), take()
        if flags >> 5 == 1 and 0xe1 <= mode <= 0xef:
            return cursor, f's.shift_word_signed_left({flags & 31}, {mode - 0xe0});'
        if flags >> 5 == 1 and mode == 0xf4:
            count = take(signed=True)
            if -32 < count < 0:
                return cursor, f's.shift_word_signed_right({flags & 31}, {-count});'
    if opcode == 0x81:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.multiply_signed_byte({mode & 31}, s.r[{flags & 31}]);'
    if opcode in (0x83, 0xbb):
        flags, mode = take(), take()
        if opcode == 0xbb and flags == 0x80 and mode == 0xf4:
            count = take(signed=True)
            if -16 <= count < 0:
                dest = cpp_address(take())
                return cursor, f's.shift_half_signed_right_at({dest}, {-count});'
        if opcode == 0x83 and flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.multiply_signed_half({mode & 31}, s.r[{flags & 31}]);'
        if flags >> 5 == 1:
            if opcode == 0x83 and 0xe0 <= mode <= 0xef:
                return cursor, f's.multiply_signed_half({flags & 31}, {mode - 0xe0});'
            if opcode == 0xbb and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
                count = take(signed=True) if mode == 0xf4 else mode - 0xe0
                if 0 < count <= 16:
                    return cursor, f's.shift_half_signed_left({flags & 31}, {count});'
                if -16 <= count < 0:
                    return cursor, f's.shift_half_signed_right({flags & 31}, {-count});'
    if opcode == 0x82:
        flags, mode = take(), take()
        if flags == 0xc0 and mode >> 5 == 4:
            reg = mode & 31
            dest = cpp_address(take())
            return cursor, (f'{{ const auto value = s.read16(s.r[{reg}]); s.r[{reg}] += 2; '
                            f's.add_half_at({dest}, value); }}')
        if flags >> 5 == 3 and mode >> 5 == 4:
            reg = mode & 31
            return cursor, (f'{{ const auto value = s.read16(s.r[{reg}]); s.r[{reg}] += 2; '
                            f's.add_half({flags & 31}, value); }}')
        if flags == 0x80 and mode < 0x80:
            src = cpp_address(mode)
            dest = cpp_address(take())
            return cursor, f's.add_half_at({dest}, s.read16({src}));'
        if flags >> 5 == 1 and mode == 0xf4:
            value = take(2)
            return cursor, f's.add_half({flags & 31}, {hx(value)});'
        if flags >> 5 == 1 and (mode < 0x80 or mode == 0xf3):
            src = cpp_address(mode)
            return cursor, f's.add_half({flags & 31}, s.read16({src}));'
        if flags == 0x80 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take(2) if mode == 0xf4 else mode - 0xe0
            dest = cpp_address(take())
            return cursor, f's.add_half_at({dest}, {hx(value)});'
        if flags <= 0x1f and (mode < 0x80 or mode == 0xf3):
            dest = cpp_address(mode)
            return cursor, f's.add_half_at({dest}, s.r[{flags}]);'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.add_half({mode & 31}, s.r[{flags & 31}]);'
        if flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            return cursor, f's.add_half({flags & 31}, {hx(mode - 0xe0)});'
    if opcode == 0x94:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.add_carry_word({mode & 31}, s.r[{flags & 31}]);'
    if opcode in (0x80, 0x84):
        flags, mode = take(), take()
        if opcode == 0x84 and flags >> 5 == 2 and mode >> 5 == 6:
            dest = indexed_address(mode, 4)
            return cursor, f's.add_word_at({dest}, s.r[{flags & 31}]);'
        if opcode == 0x80 and flags == 0x80 and mode < 0x80:
            src = cpp_address(mode)
            dest = cpp_address(take())
            return cursor, f's.add_byte_at({dest}, s.read8({src}));'
        if opcode == 0x80 and flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, f's.add_byte_at({dest}, s.r[{flags}]);'
        if opcode == 0x84 and flags == 0x80 and 0xe0 <= mode <= 0xef:
            dest = cpp_address(take())
            return cursor, f's.add_word_at({dest}, {mode - 0xe0});'
        if opcode == 0x84 and flags == 0x80 and mode == 0xf4:
            value = take(4)
            dest = cpp_address(take())
            return cursor, f's.add_word_at({dest}, {hx(value & 0xffffffff)});'
        if opcode == 0x80 and flags == 0x80 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take() if mode == 0xf4 else mode - 0xe0
            dest = cpp_address(take())
            return cursor, f's.add_byte_at({dest}, {value});'
        if opcode == 0x84 and flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, f's.add_word_at({dest}, s.r[{flags}]);'
        if flags >> 5 == 1 and mode < 0x80:
            src = cpp_address(mode)
            width = 'byte' if opcode == 0x80 else 'word'
            bits = 8 if opcode == 0x80 else 32
            return cursor, f's.add_{width}({flags & 31}, s.read{bits}({src}));'
        if flags >> 5 == 1 and (0xe0 <= mode <= 0xef or mode == 0xf4):
            value = take(1 if opcode == 0x80 else 4) if mode == 0xf4 else mode - 0xe0
            width = 'byte' if opcode == 0x80 else 'word'
            return cursor, f's.add_{width}({flags & 31}, {hx(value)});'
        if flags >> 5 == 2 and mode >> 5 == 3:
            width = 'byte' if opcode == 0x80 else 'word'
            return cursor, f's.add_{width}({mode & 31}, s.r[{flags & 31}]);'
    if opcode in (0xa0, 0x88, 0xb0):
        flags, mode = take(), take()
        if opcode == 0x88 and flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, f's.or_byte_at({dest}, s.r[{flags}]);'
        if opcode == 0x88 and flags >> 5 == 3 and mode < 0x60:
            pointer = cpp_address(mode)
            offset = hx(take((1, 2, 4)[mode >> 5], signed=True) & 0xffffffff)
            reg = flags & 31
            return cursor, f's.logic_byte({reg}, s.r[{reg}] | s.read8(s.read32({pointer}) + {offset}));'
        if opcode == 0x88 and flags >> 5 == 1 and mode < 0x80:
            src = cpp_address(mode)
            reg = flags & 31
            return cursor, f's.logic_byte({reg}, s.r[{reg}] | s.read8({src}));'
        if opcode in (0x88, 0xb0) and flags >> 5 == 3 and mode >> 5 == 4:
            reg = flags & 31
            operator = {0x88: '|', 0xb0: '^'}[opcode]
            return cursor, (f'{{ const auto value = s.read_byte_postincrement({mode & 31}); '
                            f's.logic_byte({reg}, s.r[{reg}] {operator} value); }}')
        if flags >> 5 == 1 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take() if mode == 0xf4 else mode - 0xe0
            reg = flags & 31
            operator = {0xa0: '&', 0x88: '|', 0xb0: '^'}[opcode]
            return cursor, f's.logic_byte({reg}, s.r[{reg}] {operator} {hx(value)});'
        if flags == 0x80:
            if mode == 0xf4 or 0xe0 <= mode <= 0xef:
                value = take() if mode == 0xf4 else mode - 0xe0
                dest = cpp_address(take())
                helper = {0xa0: 'and_byte_at', 0x88: 'or_byte_at', 0xb0: 'xor_byte_at'}[opcode]
                return cursor, f's.{helper}({dest}, {hx(value)});'
        if flags >> 5 == 2 and mode >> 5 == 3:
            dest = mode & 31
            operator = {0xa0: '&', 0x88: '|', 0xb0: '^'}[opcode]
            return cursor, f's.logic_byte({dest}, s.r[{dest}] {operator} s.r[{flags & 31}]);'
    if opcode == 0x85:
        flags, mode = take(), take()
        if flags >> 5 == 1 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take(4) if mode == 0xf4 else mode - 0xe0
            return cursor, f's.multiply_signed_word({flags & 31}, {hx(value)});'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.multiply_signed_word({mode & 31}, s.r[{flags & 31}]);'
    if opcode == 0x50:
        flags, mode = take(), take()
        if flags >> 5 == 1 and 0xe1 <= mode <= 0xef:
            reg = flags & 31
            return cursor, f's.logic_byte({reg}, static_cast<std::int8_t>(s.r[{reg}]) % {mode - 0xe0});'
    if opcode == 0xa1:
        flags, mode = take(), take()
        if flags >> 5 == 1 and 0xe1 <= mode <= 0xef:
            reg = flags & 31
            return cursor, f's.logic_byte({reg}, static_cast<std::int8_t>(s.r[{reg}]) / {mode - 0xe0});'
    if opcode == 0xa3:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.divide_half({mode & 31}, static_cast<std::int16_t>(s.r[{flags & 31}]));'
        if flags >> 5 == 1 and mode == 0xf4:
            value = take(2, signed=True)
            return cursor, f's.divide_half({flags & 31}, {value});'
    if opcode == 0x93:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.multiply_unsigned_half({mode & 31}, s.r[{flags & 31}]);'
        if flags >> 5 == 1 and mode < 0x80:
            src = cpp_address(mode)
            return cursor, f's.multiply_unsigned_half({flags & 31}, s.read16({src}));'
    if opcode == 0xb3:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.divide_unsigned_half({mode & 31}, s.r[{flags & 31}]);'
        if flags >> 5 == 1 and mode < 0x80:
            src = cpp_address(mode)
            return cursor, f's.divide_unsigned_half({flags & 31}, s.read16({src}));'
    if opcode == 0xb5:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.divide_unsigned_word({mode & 31}, s.r[{flags & 31}]);'
    if opcode == 0xa5:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.divide_word({mode & 31}, s.r[{flags & 31}]);'
        if flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            return cursor, f's.divide_word({flags & 31}, {hx(mode - 0xe0)});'
    if opcode == 0xb6:
        flags, mode = take(), take()
        if flags >> 5 == 1 and (flags & 31) < 31 and 0xe1 <= mode <= 0xef:
            return cursor, f's.divide_unsigned_extended({flags & 31}, {hx(mode - 0xe0)});'
    if opcode == 0xb4:
        flags, mode = take(), take()
        if flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            return cursor, f's.logic_xor_word({flags & 31}, {mode - 0xe0});'
        if flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, (f'{{ const auto value = s.read_word_postincrement({mode & 31}); '
                            f's.logic_xor_word({flags & 31}, value); }}')
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.xor_word({flags & 31}, {mode & 31});'
    if opcode == 0x1c:
        flags, mode = take(), take()
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.r[{mode & 31}] = static_cast<std::int16_t>(s.r[{flags & 31}]);'
        if flags >> 5 == 1 and mode == 0xf4:
            value = take(2, signed=True)
            return cursor, f's.r[{flags & 31}] = {hx(value & 0xffffffff)};'
        if flags >> 5 == 1 and 0xe0 <= mode <= 0xef:
            return cursor, f's.r[{flags & 31}] = {mode - 0xe0};'
        if flags >> 5 == 3 and mode >> 5 == 6:
            src = indexed_address(mode, 2)
            return cursor, f's.r[{flags & 31}] = static_cast<std::int16_t>(s.read16({src}));'
        if flags >> 5 == 1 and mode < 0x80:
            src = cpp_address(mode)
            return cursor, f's.r[{flags & 31}] = static_cast<std::int16_t>(s.read16({src}));'
        if flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, (f's.r[{flags & 31}] = static_cast<std::int16_t>'
                            f'(s.read_half_postincrement({mode & 31}));')
    if opcode == 0x1d:
        flags, mode = take(), take()
        if flags == 0x80 and mode == 0xf4:
            value = take(2)
            dest = cpp_address(take())
            return cursor, f's.write32({dest}, {hx(value)});'
        if flags <= 0x1f and mode < 0x80:
            dest = cpp_address(mode)
            return cursor, f's.write32({dest}, static_cast<std::uint16_t>(s.r[{flags}]));'
        if flags >> 5 == 3 and mode >> 5 == 6:
            src = indexed_address(mode, 2)
            return cursor, f's.r[{flags & 31}] = s.read16({src});'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.r[{mode & 31}] = static_cast<std::uint16_t>(s.r[{flags & 31}]);'
        if flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, f's.load_postincrement_half({mode & 31}, {flags & 31});'
        if 0x20 <= flags <= 0x3f and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take(2) if mode == 0xf4 else mode - 0xe0
            return cursor, f's.r[{flags & 31}] = {hx(value)};'
        if flags >> 5 == 1 and (mode < 0xe0 or mode == 0xf3):
            src = cpp_address(mode)
            return cursor, f's.r[{flags & 31}] = s.read16({src});'
    if opcode == 0xd7 and pc in (0x104378, 0x1044e3, 0x104567, 0x104689, 0x10481f, 0x10491e, 0x1049fc, 0x104b26, 0x104caa, 0x104d17, 0x084478, 0x137db5, 0x137e8e, 0x115886, 0x95547, 0x6e577, 0x6c8f6, 0x677ef, 0x6c75b, 0x11e773, 0x11e524, 0x79d8c, 0x79d97, 0x7957f, 0x1041e5, 0x111864, 0x104135, 0x60577, 0x60547, 0x134a4b, 0x84a10, 0x8431b, 0x92238, 0x6ed7d, 0x6ee70, 0x6efc8, 0x6dcc7, 0x6dcf6, 0x8773b, 0x87183, 0x87086, 0x69029, 0x7151c, 0x6b083, 0x6e9e7, 0x9a6dd, 0x732cc, 0x10c0e2, 0x10909d, 0x10ef25, 0x13083b, 0x1381a4, 0x1329b0, 0x060153, 0x130d5d, 0x10399d, 0x064208, 0x101ed1, 0x101cb6, 0x1338cf, 0x102c49, 0x0656a4, 0x1053d3, 0x06f79c, 0x105b3c, 0x0729bc, 0x0732c1, 0x11d148, 0x11db3f, 0x06f167, 0x076756, 0x076f1f, 0x076f2a, 0x094eec, 0x115238, 0x1012aa, 0x064034, 0x06326b, 0x06318b, 0x0632f2, 0x063593, 0x0636b8, 0x10e793, 0x108871, 0x10b94f, 0x069db5, 0x097d01, 0x069eab, 0x06a596, 0x06a719, 0x070da4, 0x070188, 0x069b25, 0x070fa9, 0x06d0b4, 0x06ab2d, 0x090213, 0x08df09, 0x08dfac, 0x08e48b):
        index, branch, stride, count, delta = {
            0x13083b: (2, 0x6a, 2, 7, 7), 0x1381a4: (0, 0x7a, 3, 3, 7),
            0x137db5: (0, 0x7a, 3, 2, 7), 0x137e8e: (0, 0x7a, 3, 2, 7),
            0x084478: (3, 0x7a, 3, 10, 0x1ad6),  # tail (entries 34-43) of the 0x85ee8 table
            # Stage-state switches (index R0, table follows the 7-byte instruction):
            0x104378: (0, 0x7a, 3, 5, 7), 0x1044e3: (0, 0x7a, 3, 3, 7), 0x104567: (0, 0x7a, 3, 7, 7), 0x104689: (0, 0x7a, 3, 6, 7), 0x10481f: (0, 0x7a, 3, 6, 7), 0x10491e: (0, 0x7a, 3, 3, 7), 0x1049fc: (0, 0x7a, 3, 2, 7), 0x104b26: (0, 0x7a, 3, 3, 7), 0x104caa: (0, 0x7a, 3, 2, 7), 0x104d17: (0, 0x7a, 3, 5, 7),
            0x1329b0: (0, 0x7a, 3, 11, 10),
            0x060153: (0, 0x7a, 3, 6, 7),
            0x130d5d: (4, 0x7a, 3, 10, 7),
            0x10399d: (0, 0x7a, 3, 34, 0x180b),
            0x064208: (0, 0x7a, 3, 7, 7),
            0x101ed1: (0, 0x7a, 3, 3, 0x1eb),
            0x101cb6: (0, 0x7a, 3, 4, 7),
            0x1338cf: (0, 0x7a, 3, 3, 7),
            0x102c49: (0, 0x7a, 3, 2, 7),
            0x0656a4: (0, 0x7a, 3, 8, 7),
            0x1053d3: (0, 0x7a, 3, 70, 0x2012),
            0x06f79c: (0, 0x7a, 3, 4, 7),
            0x105b3c: (3, 0x7a, 3, 14, 0x19fc),
            0x0729bc: (0, 0x7a, 3, 103, 0x1ff3),
            0x0732c1: (1, 0x7a, 3, 4, 0x1814),
            0x11d148: (1, 0xd6, 6, 4, 7),
            0x11db3f: (1, 0xd6, 6, 4, 7),
            0x06f167: (0, 0x7a, 3, 4, 7),
            0x076756: (0, 0x7a, 3, 102, 0x1b00),
            0x076f1f: (1, 0x7a, 3, 4, 0x145a),
            0x076f2a: (3, 0x7a, 3, 8, 0x143d),
            0x094eec: (0, 0x7a, 3, 41, 0xb27),
            0x115238: (0, 0x7a, 3, 44, 0x981),
            0x1012aa: (0, 0x7a, 3, 2, 7),
            0x064034: (0, 0x7a, 3, 4, 7),
            0x06326b: (0, 0x7a, 3, 13, 7),
            0x06318b: (0, 0x7a, 3, 2, 7),
            0x0632f2: (0, 0x7a, 3, 4, 7),
            0x069db5: (0, 0x7a, 3, 4, 7),
            0x069eab: (0, 0x7a, 3, 2, 7),
            0x06a596: (0, 0x7a, 3, 3, 7),
            0x06a719: (0, 0x7a, 3, 2, 7),
            0x06ab2d: (0, 0x7a, 3, 6, 7),
            0x090213: (0, 0x7a, 3, 4, 7),
            0x08df09: (0, 0x7a, 3, 95, 0x2776),
            0x08dfac: (3, 0x7a, 3, 10, 0x27d2),
            0x08e48b: (3, 0x7a, 3, 10, 0x22f3),
            0x070da4: (0, 0x7a, 3, 2, 7),
            0x070188: (0, 0x7a, 3, 6, 7),
            0x069b25: (0, 0x7a, 3, 4, 7),
            0x070fa9: (0, 0x7a, 3, 4, 7),
            0x06d0b4: (0, 0x7a, 3, 4, 7),
            0x097d01: (0, 0x7a, 3, 29, 0xa3d),
            0x10e793: (0, 0x7a, 3, 70, 0x1d01),
            0x108871: (0, 0x7a, 3, 73, 0x1db2),
            0x10b94f: (0, 0x7a, 3, 71, 0x1c44),
            0x10ef25: (3, 0x7a, 3, 14, 0x16c2),
            0x10909d: (3, 0x7a, 3, 14, 0x16e2),
            0x10c0e2: (3, 0x7a, 3, 14, 0x1607),
            0x732cc: (3, 0x7a, 3, 13, 0x17f7),
            0x9a6dd: (0, 0x7a, 3, 7, 0x727),
            0x6e9e7: (0, 0x7a, 3, 3, 0x7),
            0x6b083: (0, 0x7a, 3, 4, 0x7),
            0x7151c: (0, 0x7a, 3, 6, 0x3bf),
            0x69029: (0, 0x7a, 3, 2, 0x7),
            0x87086: (0, 0x7a, 3, 96, 0x1742),
            0x87183: (3, 0x7a, 3, 10, 0x1747),
            0x7957f: (0, 0x7a, 3, 103, 0x169f),
            0x11e524: (0, 0x7a, 3, 4, 0x80),
            0x11e773: (0, 0x7a, 3, 4, 0x07),
            0x6c75b: (0, 0x7a, 3, 3, 0x07),
            0x677ef: (0, 0x7a, 3, 4, 0x07),
            0x6c8f6: (0, 0x7a, 3, 4, 0x07),
            0x6e577: (0, 0x7a, 3, 4, 0x07),
            0x95547: (3, 0x7a, 3, 41, 0x529),
            0x115886: (3, 0x7a, 3, 44, 0x399),
            0x79d8c: (1, 0x7a, 3, 103, 0xfb8),
            0x79d97: (3, 0x7a, 3, 103, 0xf9b),
            0x8773b: (3, 0x7a, 3, 10, 0x118f),
            0x6dcf6: (0, 0x7a, 3, 4, 0x7),
            0x6dcc7: (0, 0x7a, 3, 5, 0x7),
            0x6efc8: (0, 0x7a, 3, 3, 0x7),
            0x6ee70: (0, 0x7a, 3, 3, 0x7),
            0x6ed7d: (0, 0x7a, 3, 4, 0x7),
            0x92238: (0, 0x7a, 3, 41, 0xbf6),
            0x8431b: (0, 0x7a, 3, 97, 0x1b31),
            0x84a10: (3, 0x7a, 3, 10, 0x153e),
            0x134a4b: (0, 0x7a, 3, 8, 0x7),
            0x60547: (0, 0x7a, 3, 5, 0x7),
            0x60577: (0, 0x7a, 3, 4, 0x7),
            0x104135: (0, 0x7a, 3, 4, 0x7),
            0x1041e5: (0, 0x7a, 3, 7, 0x7),
            0x111864: (0, 0x7a, 3, 44, 0xa9b),
            0x0636b8: (0, 0x7a, 3, 4, 7),
            0x063593: (0, 0x7a, 3, 4, 7),
        }[pc]
        if take() == (0xc0 | index) and take() == 0xf2:
            base = (pc + take(4, signed=True)) & MASK
            start = base - {0x1053d3: 6, 0x10b94f: 6, 0x10e793: 6, 0x108871: 6, 0x8431b: 3, 0x79d8c: 99 * 3, 0x79d97: 93 * 3, 0x115886: 34 * 3, 0x95547: 31 * 3, 0x7957f: 3, 0x1329b0: 3, 0x105b3c: 9, 0x0729bc: 3, 0x076756: 3, 0x10ef25: 9, 0x10909d: 9, 0x10c0e2: 9, 0x732cc: 9, 0x076f2a: 6}.get(pc, 0)
            entries = tuple(start + stride * i for i in range(count))
            if base == pc + delta and all(rom[rom_offset(entry)] == branch for entry in entries):
                edges = tuple((entry, f's.r[{index}] == {hx((entry - base) & 0xffffffff)}') for entry in entries)
                if pc == 0x102c49 and rom[rom_offset(base + 6)] == 0xa2:
                    edges += ((base + 6, f's.r[{index}] == 6'),)
                if pc in (0x0656a4, 0x134a4b) and rom[rom_offset(base + 24)] == {0x0656a4: 0xf0, 0x134a4b: 0xba}[pc]:
                    edges += ((base + 24, f's.r[{index}] == 24'),)
                return None, "", *edges
    if opcode == 0xd6 and pc in (0x115b78, 0x112169) and rom[rom_offset(cursor)] == 0x60:
        return None, "", *((dest, f"(s.r[0] & 0xffffffu) == {hx(dest)}")
                           for dest in (0x1052a2, 0x10873f, 0x10b81e, 0x10e662))
    if opcode == 0xd6 and pc == 0x1117da and rom[rom_offset(cursor)] == 0x6c:
        # The 0x1187b0 entry sets R12 to its own continuation, just like
        # the two previously reached character routines.
        return None, "", *((dest, f"(s.r[12] & 0xffffffu) == {hx(dest)}")
                           for dest in (0x1151b0, 0x1117dc, 0x1187c4))
    # Four-roster tail dispatches and local state calls read bounded ROM
    # pointer tables. Reuse the same rows for the alternate character paths.
    pointer_jumps = {
        0x71350: (0x7191a, 4),
        0x111bf2: (0x112394, 4), 0x1155c6: (0x112394, 4),
        0x111e5e: (0x1123a4, 4), 0x11585e: (0x1123a4, 4),
        0x118bda: (0x112394, 4), 0x118e4d: (0x1123a4, 4),
        0x119034: (0x112384, 4),
    }
    if opcode == 0xd6 and pc in pointer_jumps and take() == 0x60:
        base, count = pointer_jumps[pc]
        # These Goah entry points load R0 from the same four-roster tables
        # immediately before the tail jump. Reject a different ROM layout.
        if pc in (0x118bda, 0x118e4d, 0x119034) and (
                rom[rom_offset(pc - 8):rom_offset(pc)] != b'\x2d\x60\xc0\xf3' + base.to_bytes(4, 'little')):
            raise Unsupported('unexpected Goah character tail table load')
        targets = (int.from_bytes(rom[a:a + 4], 'little') for a in range(base, base + count * 4, 4))
        return None, "", *((dest, f"(s.r[0] & 0xffffffu) == {hx(dest)}") for dest in targets)
    # Cave combat handlers load R10 with their respective follow-up states.
    cave_combat_tails = {0x7937a: 0x79426, 0x7c1c9: 0x7c275, 0x8161e: 0x8168f}
    if opcode == 0xd6 and pc in cave_combat_tails and rom[rom_offset(cursor)] == 0x6a:
        dest = cave_combat_tails[pc]
        return None, "", (dest, f"(s.r[10] & 0xffffffu) == {hx(dest)}")
    # Two callers set R16 to their respective retry loop at 0x064ea6 and
    # 0x064f2a before reaching this courtyard object dispatcher.
    if opcode == 0xd6 and pc == 0x065054 and take() == 0x70:
        return None, '', *((dest, f'(s.r[16] & 0xffffffu) == {hx(dest)}')
                           for dest in (0x064ead, 0x064f31))
    if opcode == 0xd6 and pc in (0x134c18, 0x064748, 0x07659d, 0x105315, 0x1087b3, 0x10b891, 0x10e6d5, 0x10120d):
        if pc in (0x134c18, 0x10120d) and take() == 0x6a:
            return None, "", *((dest, f"(s.r[10] & 0xffffffu) == {hx(dest)}")
                               for dest in ((0x072880, 0x07660e, 0x094dc5, 0x071487, 0x07282a, 0x0765b9, 0x092114, 0x079426, 0x079396, 0x07c1e5, 0x07c275, 0x07ee5d, 0x08168f, 0x08163a, 0x0829b8, 0x08424c, 0x097bda, 0x08ddf4, 0x08de21) if pc == 0x134c18 else (0x10120f, 0x101230, 0x101251)))
        if pc in (0x134c18, 0x10120d):
            raise Unsupported("gameplay jump operand")
        if take() == 0x6a:
            if pc in (0x105315, 0x1087b3, 0x10b891, 0x10e6d5):
                # The shared ROM pointer table at 0x10759c also selects
                # 0x1187b0 (observed during Goah's upper-deck combat).
                return None, "", *((dest, f"(s.r[10] & 0xffffffu) == {hx(dest)}")
                                   for dest in (0x11519c, 0x11178c, 0x1187b0))
            dest = {0x064748: 0x101e19, 0x07659d: 0x07660e, 0x105315: 0x11519c, 0x1087b3: 0x11519c, 0x10b891: 0x11519c, 0x10e6d5: 0x11519c}[pc]
            return dest, (f'if ((s.r[10] & 0xffffffu) != {hx(dest)}) '
                          '{ return "untranslated gameplay jump target"; }')
        raise Unsupported('gameplay jump operand')
    if opcode == 0xd6 and pc == 0x07280e and take() == 0x6a:
        # The enclosing 0x0727cd path loads R10 with PC + 0xb3.
        return 0x072880, ('if ((s.r[10] & 0xffffffu) != 0x072880u) '
                          'return "untranslated combat jump target";')
    if opcode == 0xd6 and pc == 0x102b04:
        # The scene transition at 0x101a73 installs this RAM callback.
        ptr = cpp_address(take())
        return None, '', (0x101ca1, f'({ptr} & 0xffffffu) == 0x101ca1u')
    if opcode == 0xd6 and pc == 0x138671:
        ptr = cpp_address(take())
        return None, "", *((dest, f"({ptr} & 0xffffffu) == {hx(dest)}")
                           for dest in (0x138675, 0x1386e2, 0x13938c, 0x1393bc, 0x13a40f))
    if opcode == 0xd6:
        return direct_address(take()) & MASK, '/* direct jump */'
    if opcode == 0x13 and take() == 0x80:
        mode = take()
        if mode != 0xf4 and not 0xe0 <= mode <= 0xef:
            raise Unsupported("UPDPSW value mode")
        value = take(4) if mode == 0xf4 else mode - 0xe0
        if take() == 0xf4:
            mask = take(4)
            # Only the interrupt-enable field; interrupt delivery is not modeled.
            if mask == 0x40000:
                return cursor, f's.psw = (s.psw & ~{hx(mask)}) | {hx(value & mask)};'
    if opcode == 0x12 and take() == 0x80 and take() == 0xf4:
        value, dest = take(4), take()
        if 0xe0 <= dest <= 0xef:
            return cursor, f's.pr[{dest - 0xe0}] = {hx(value)};'
        raise Unsupported('LDPR selector mode')
    if opcode in (0x40, 0x42, 0x44):
        flags = take()
        if 0x20 <= flags <= 0x3f:
            source = cpp_address(take())
            return cursor, f's.r[{flags & 31}] = {source};'
        if flags >> 5 == 3:
            index = take()
            if index < 0x60:
                pointer = cpp_address(index)
                offset = hx(take((1, 2, 4)[index >> 5], signed=True) & 0xffffffff)
                return cursor, f's.r[{flags & 31}] = s.read32({pointer}) + {offset};'
            base = take()
            if index >> 5 == 6 and base >> 5 == 5:
                width = {0x40: 1, 0x42: 2, 0x44: 4}[opcode]
                pointer = cpp_address(0x20 | (base & 31))
                return cursor, f's.r[{flags & 31}] = s.read32({pointer}) + {width}u * s.r[{index & 31}];'
            if index >> 5 == 6 and (base < 0x80 or base in (0xf2, 0xf3)):
                width = {0x40: 1, 0x42: 2, 0x44: 4}[opcode]
                source = cpp_address(base)
                return cursor, f's.r[{flags & 31}] = {source} + {width}u * s.r[{index & 31}];'
        if flags == 0xc0:
            index, base_mode = take(), take()
            if index >> 5 == 6 and (base_mode < 0x80 or base_mode in (0xf2, 0xf3)):
                width = {0x40: 1, 0x42: 2, 0x44: 4}[opcode]
                base = cpp_address(base_mode)
                dest = cpp_address(take())
                return cursor, f's.write32({dest}, {base} + {width}u * s.r[{index & 31}]);'
        if flags == 0x80:
            source = cpp_address(take())
            dest = cpp_address(take())
            return cursor, f's.write32({dest}, {source});'
        if flags == 0xa0:
            source = cpp_address(take())
            dest = take()
            if dest >> 5 == 4:
                return cursor, f's.store_postincrement_word_value({source}, {dest & 31});'
            if 0xa0 <= dest <= 0xbf:
                reg = dest & 31
                return cursor, f's.store_predecrement_word({reg}, {source});'
        raise Unsupported('MOVEAB format')
    if opcode == 0x2b:
        flags, mode = take(), take()
        if flags == 0x80:
            src = cpp_address(mode)
            dest = cpp_address(take())
            return cursor, f's.write16({dest}, s.read32({src}));'
        if flags == 0xe0 and mode >> 5 == 4:
            dest = take()
            if dest >> 5 == 4:
                return cursor, (f'{{ const auto value = s.read_word_postincrement({mode & 31}); '
                                f's.write16(s.r[{dest & 31}], value); s.r[{dest & 31}] += 2; }}')
    if opcode == 0x2d:
        flags, mode = take(), take()
        if flags == 0xa0 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take(4) if mode == 0xf4 else mode - 0xe0
            dest = take()
            if dest >> 5 == 4:
                return cursor, f's.store_postincrement_word_value({hx(value)}, {dest & 31});'
        if flags == 0xc0 and mode < 0x60:
            pointer = cpp_address(mode)
            offset = hx(take((1, 2, 4)[mode >> 5], signed=True) & 0xffffffff)
            dest = cpp_address(take())
            return cursor, f's.write32({dest}, s.read32(s.read32({pointer}) + {offset}));'
        if flags >> 5 == 3 and mode < 0x60:
            pointer = cpp_address(mode)
            offset = hx(take((1, 2, 4)[mode >> 5], signed=True) & 0xffffffff)
            return cursor, f's.r[{flags & 31}] = s.read32(s.read32({pointer}) + {offset});'
        if flags >> 5 == 3 and mode >> 5 == 5:
            reg = mode & 31
            return cursor, f's.r[{reg}] -= 4; s.r[{flags & 31}] = s.read32(s.r[{reg}]);'
        if flags >> 5 == 3 and mode >> 5 == 6:
            base = cpp_address(take())
            return cursor, f's.r[{flags & 31}] = s.read32({base} + 4u * s.r[{mode & 31}]);'
        if flags >> 5 == 3 and mode >> 5 == 4:
            return cursor, f's.r[{flags & 31}] = s.read_word_postincrement({mode & 31});'
        if flags >> 5 == 2 and mode >> 5 == 3:
            return cursor, f's.r[{mode & 31}] = s.r[{flags & 31}];'
        if flags <= 0x1f:
            dest = cpp_address(mode)
            return cursor, f's.write32({dest}, s.r[{flags}]);'
        if 0x20 <= flags <= 0x3f:
            if 0xe0 <= mode <= 0xef:
                return cursor, f's.r[{flags & 31}] = {hx(mode - 0xe0)};'
            if mode == 0xf4:
                value = take(4)
                return cursor, f's.r[{flags & 31}] = {hx(value)};'
            src = cpp_address(mode)
            return cursor, f's.r[{flags & 31}] = s.read32({src});'
        if flags >> 5 == 2 and mode >> 5 == 4:
            return cursor, f's.store_postincrement_word({flags & 31}, {mode & 31});'
        if flags == 0xa0 and mode < 0x80:
            src = cpp_address(mode)
            dest = take()
            if dest >> 5 == 4:
                return cursor, f's.store_postincrement_word_value(s.read32({src}), {dest & 31});'
        if flags == 0xc0 and mode >> 5 == 6:
            base = cpp_address(take())
            dest = cpp_address(take())
            return cursor, f's.write32({dest}, s.read32({base} + 4u * s.r[{mode & 31}]));'
        if flags == 0xc0 and mode >> 5 == 5:
            dest = cpp_address(take())
            reg = mode & 31
            return cursor, f'{{ s.r[{reg}] -= 4; const auto value = s.read32(s.r[{reg}]); s.write32({dest}, value); }}'
        if flags == 0xc0 and mode >> 5 == 4:
            dest = cpp_address(take())
            return cursor, f'{{ const auto value = s.read_word_postincrement({mode & 31}); s.write32({dest}, value); }}'
        if flags == 0xe0 and mode >> 5 == 4:
            dest = take()
            if dest >> 5 == 4:
                return cursor, f's.copy_word_postincrement({mode & 31}, {dest & 31});'
        if flags == 0x80 and (mode == 0xf4 or 0xe0 <= mode <= 0xef):
            value = take(4) if mode == 0xf4 else mode - 0xe0
            dest = cpp_address(take())
            return cursor, f's.write32({dest}, {hx(value)});'
        if flags == 0x80:
            src = cpp_address(mode)
            dest = cpp_address(take())
            return cursor, f's.write32({dest}, s.read32({src}));'
        raise Unsupported('MOVW format')
    if opcode == 0x09:
        flags = take()
        if flags == 0xc0 and rom[rom_offset(cursor)] < 0x60:
            mode = take()
            pointer = cpp_address(mode)
            offset = hx(take((1, 2, 4)[mode >> 5], signed=True) & 0xffffffff)
            dest = cpp_address(take())
            return cursor, f's.write8({dest}, s.read8(s.read32({pointer}) + {offset}));'
        if flags >> 5 == 3:
            mode = take()
            if mode >> 5 == 5:
                reg = mode & 31
                return cursor, f'{{ const auto value = s.read8(--s.r[{reg}]); s.set_byte({flags & 31}, value); }}'
            if mode >> 5 == 6:
                src = indexed_address(mode, 1)
                return cursor, f's.set_byte({flags & 31}, s.read8({src}));'
            if mode < 0x60:
                pointer = cpp_address(mode)
                offset = hx(take((1, 2, 4)[mode >> 5], signed=True) & 0xffffffff)
                return cursor, f's.set_byte({flags & 31}, s.read8(s.read32({pointer}) + {offset}));'
            if mode >> 5 == 4:
                return cursor, f's.load_postincrement_byte({mode & 31}, {flags & 31});'
        if flags >> 5 == 2:
            mode = take()
            if mode >> 5 == 6:
                dest = indexed_address(mode, 1)
                return cursor, f's.write8({dest}, s.r[{flags & 31}]);'
            if mode < 0x20:
                pointer = cpp_address(mode)
                offset = hx(take(signed=True) & 0xffffffff)
                return cursor, f's.write8(s.read32({pointer}) + {offset}, s.r[{flags & 31}]);'
            if mode >> 5 == 5:
                return cursor, (f'{{ const auto value = s.r[{flags & 31}]; '
                                f's.write8(--s.r[{mode & 31}], value); }}')
            if mode >> 5 == 3:
                return cursor, f's.set_byte({mode & 31}, s.r[{flags & 31}]);'
            if mode >> 5 == 4:
                return cursor, f's.store_postincrement_byte({flags & 31}, {mode & 31});'
        if flags <= 0x1f:
            dest = cpp_address(take())
            return cursor, f's.write8({dest}, static_cast<std::uint8_t>(s.r[{flags}]));'
        if flags >> 5 == 1:
            mode = take()
            if mode == 0xf4 or 0xe0 <= mode <= 0xef:
                value = take() if mode == 0xf4 else mode - 0xe0
                return cursor, f's.set_byte({flags & 31}, {hx(value)});'
            src = cpp_address(mode)
            return cursor, f's.set_byte({flags & 31}, s.read8({src}));'
        if flags == 0xa0:
            mode = take()
            if mode == 0xf4 or 0xe0 <= mode <= 0xef:
                value = take() if mode == 0xf4 else mode - 0xe0
                dest = take()
                if dest < 0x60:
                    # M2=1: double displacement through a memory pointer.
                    pointer = cpp_address(dest)
                    offset = hx(take((1, 2, 4)[dest >> 5], signed=True) & 0xffffffff)
                    return cursor, f's.write8(s.read32({pointer}) + {offset}, {hx(value)});'
                if dest >> 5 == 4:
                    return cursor, f's.write8(s.r[{dest & 31}]++, {hx(value)});'
            if mode < 0x80:
                src = cpp_address(mode)
                dest = take()
                if dest >> 5 == 4:
                    return cursor, f'{{ const auto value = s.read8({src}); s.write8(s.r[{dest & 31}]++, value); }}'
        if flags == 0xe0:
            src, dst = take(), take()
            if src >> 5 == 6 and dst >> 5 == 5:
                pointer = cpp_address(0x20 | (dst & 31))
                dest = take()
                if dest >> 5 == 4:
                    return cursor, (f'{{ const auto value = s.read8(s.read32({pointer}) + s.r[{src & 31}]); '
                                    f's.write8(s.r[{dest & 31}]++, value); }}')
            if src >> 5 == dst >> 5 == 4:
                return cursor, f's.copy_postincrement({src & 31}, {dst & 31});'
        if flags == 0xc0:
            mode = take()
            if mode >> 5 == 5:
                dest = cpp_address(take())
                return cursor, f'{{ const auto value = s.read8(--s.r[{mode & 31}]); s.write8({dest}, value); }}'
            if mode >> 5 == 4:
                dest = cpp_address(take())
                return cursor, f'{{ const auto value = s.read_byte_postincrement({mode & 31}); s.write8({dest}, value); }}'
            if mode >> 5 == 6:
                base = cpp_address(take())
                dest = cpp_address(take())
                return cursor, f's.write8({dest}, s.read8({base} + s.r[{mode & 31}]));'
        if flags == 0x80:
            mode = take()
            if mode == 0xf4 or 0xe0 <= mode <= 0xef:
                value = take() if mode == 0xf4 else mode - 0xe0
                dest = cpp_address(take())
                return cursor, f's.write8({dest}, {hx(value)});'
            src = cpp_address(mode)
            dest = cpp_address(take())
            return cursor, f's.write8({dest}, s.read8({src}));'
    if opcode == 0xc7:
        flags = take()
        if flags >> 5 == 5:
            target = (pc + take(2, signed=True)) & MASK
            return cursor, '', (target, f's.r[{flags & 31}] == 0')
        if flags >> 5 == 2:
            target = (pc + take(2, signed=True)) & MASK
            return cursor, '', (target, f'--s.r[{flags & 31}] != 0 && !(s.psw & 1)')
        if flags >> 5 == 3:
            target = (pc + take(2, signed=True)) & MASK
            return cursor, '', (target, f'--s.r[{flags & 31}] != 0 && !(s.psw & 9)')
    if opcode == 0xc6:
        flags = take()
        if flags >> 5 == 5:
            target = (pc + take(2, signed=True)) & MASK
            return cursor, '', (target, f'--s.r[{flags & 31}] != 0')
    if opcode in (0xec, 0xe4):
        mode = take()
        if mode == 0xf4 or 0xe0 <= mode <= 0xef:
            mask = take(4) if mode == 0xf4 else mode - 0xe0
            helper = 'push_multiple' if opcode == 0xec else 'pop_multiple'
            return cursor, f's.{helper}({hx(mask)});'
    if opcode in (0xef, 0xe7):
        mode = take()
        if mode >> 5 == 3:
            reg = mode & 31
            if opcode == 0xef:
                return cursor, f's.push32(s.r[{reg}]);'
            return cursor, f's.r[{reg}] = s.pop32();'
    if opcode == 0xe6:
        dest = cpp_address(take())
        return cursor, f'{{ const auto value = s.pop32(); s.write32({dest}, value); }}'
    if opcode == 0xee:
        mode = take()
        if mode < 0x60:
            source = cpp_address(mode)
            return cursor, f's.push32(s.read32({source}));'
        if mode == 0xf4:
            value = take(4)
            # This object helper installs a synthetic return address.
            if pc == 0x13374f and value == 0x1336af:
                return cursor, f's.push32({hx(value)});', (value, None)
            return cursor, f's.push32({hx(value)});'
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


def emit(rom, return_targets=None, irq_targets=(), indirect_calls=None, *, partitioned=False, coverage=None):
    def label(pc):
        return f'pc_{pc:06x}'

    lines = ['// Generated by tools/recompile.py; do not edit.',
             '#include "machine.h"', 'const char* run_reset(Machine& s) {',
             '    goto dispatch_irq_resume;' if irq_targets else f'    goto {label(RESET)};']
    pending, seen, continuations = [*irq_targets, RESET], set(), set()
    has_dispatch = False
    lifted = set()
    failures = {}
    while pending:
        pc = pending.pop()
        if pc in seen:
            continue
        seen.add(pc)
        lines.extend((f'{label(pc)}:', f'    s.pc = {hx(pc)};'))
        if len(seen) > 65536:
            lines.append('    return "translation limit reached";')
            continue
        if irq_targets:
            lines.append('    if (s.poll_board_interrupt()) goto dispatch_irq;')
        opcode = rom[rom_offset(pc)]
        indirect = (opcode in (0xd7, 0xe9) or
                    (opcode in (0xd6, 0xe8) and rom[rom_offset(pc + 1)] not in (0xf2, 0xf3)))
        try:
            next_pc, statement, *edges = lift_instruction(rom, pc, return_targets, indirect_calls)
        except Unsupported as error:
            failures[pc] = str(error)
            if indirect and coverage is not None:
                coverage[pc] = {'opcode': hex(opcode), 'error': str(error), 'targets': []}
            lines.append(f'    return "{error}";')
            continue
        lifted.add(pc)
        if indirect and coverage is not None:
            targets = [target for target, condition in edges if condition is not None]
            if next_pc is not None:
                targets.append(next_pc)
            coverage[pc] = {'opcode': hex(opcode), 'targets': sorted(set(targets))}
        lines.append('    if (s.executed >= s.budget) return "instruction budget exhausted";')
        if irq_targets and pc == 0x133505:
            lines.append('    ++s.boot_poll_tests;')
        if irq_targets and pc == 0x13350d:
            lines.append('    s.record_boot_poll_exit();')
        if statement:
            lines.append(f'    {statement}')
        lines.append('    ++s.executed;')
        for target, condition in edges:
            if condition is None:
                continuations.add(target)
            else:
                if indirect:
                    lines.append(f'    if ({condition}) {{ s.record_dispatch({hx(pc)}, {hx(target)}); goto {label(target)}; }}')
                else:
                    lines.append(f'    if ({condition}) goto {label(target)};')
            pending.append(target)
        if next_pc is None and any(condition is not None for _, condition in edges):
            lines.append('    return "untranslated indexed jump target";')
            continue
        if next_pc is None:
            has_dispatch = True
            lines.append('    goto dispatch_irq_resume;' if irq_targets and statement.startswith('s.return_from_exception') else '    goto dispatch_return;')
            continue
        if indirect:
            lines.append(f'    s.record_dispatch({hx(pc)}, {hx(next_pc)});')
        next_pc &= MASK
        pending.append(next_pc)
        lines.append(f'    goto {label(next_pc)};')
    if coverage is not None:
        for site in coverage.values():
            site['unlifted_targets'] = {hex(t): failures.get(t, 'not lifted') for t in site['targets'] if t not in lifted}
            site['targets'] = [hex(t) for t in site['targets']]
    if partitioned:
        return emit_partitioned(lines[4:], continuations, irq_targets)
    if has_dispatch:
        lines.extend(('dispatch_return:', '    switch (s.pc) {'))
        for target in sorted(continuations):
            lines.append(f'    case {hx(target)}: goto {label(target)};')
        lines.extend(('    default: return "untranslated return target";', '    }'))
    if irq_targets:
        lines.extend(('dispatch_irq:', '    switch (s.pc) {'))
        for target in sorted(set(irq_targets)):
            lines.append(f'    case {hx(target)}: goto {label(target)};')
        lines.extend(('    default: return "untranslated interrupt vector";', '    }',
                      'dispatch_irq_resume:', '    switch (s.pc) {'))
        for target in sorted(seen):
            lines.append(f'    case {hx(target)}: goto {label(target)};')
        lines.extend(('    default: return "untranslated exception return target";', '    }'))
    return '\n'.join([*lines, '}', ''])


def emit_partitioned(blocks, continuations, irq_targets):
    """Split large host CFGs by guest code page, keeping local edges as gotos."""
    pages = {}
    for line in blocks:
        if line.startswith('pc_'):
            pc = int(line[3:-1], 16)
            page = pc >> 9
            group = pages.setdefault(page, {})
            body = group[pc] = []
        else:
            body.append(line)

    lines = ['// Generated by tools/recompile.py; do not edit.', '#include "machine.h"',
             'namespace {',
             'const char* resume_at(Machine& s, unsigned pc) { s.pc = pc; return nullptr; }']
    for name, targets, failure in (
        ('resume_return', continuations, 'untranslated return target'),
        ('resume_irq', irq_targets, 'untranslated interrupt vector'),
    ):
        lines += [f'[[maybe_unused]] const char* {name}(const Machine& s) {{', '    switch (s.pc) {']
        lines += [f'    case {hx(pc)}:' for pc in sorted(set(targets))]
        if targets:
            lines.append('        return nullptr;')
        lines += [f'    default: return "{failure}";', '    }', '}']

    edge = re.compile(r'goto pc_([0-9a-f]{6});')
    for page, group in sorted(pages.items()):
        lines += [f'const char* page_{page:x}(Machine& s) {{', '    switch (s.pc) {']
        lines += [f'    case {hx(pc)}: goto pc_{pc:06x};' for pc in sorted(group)]
        lines += ['    default: return "untranslated exception return target";', '    }']
        for pc, body in group.items():
            lines.append(f'pc_{pc:06x}:')
            for line in body:
                line = edge.sub(lambda m: m[0] if int(m[1], 16) in group else
                                f'return resume_at(s, {hx(int(m[1], 16))});', line)
                line = line.replace('goto dispatch_irq_resume;', 'return nullptr;')
                line = line.replace('goto dispatch_irq;', 'return resume_irq(s);')
                line = line.replace('goto dispatch_return;', 'return resume_return(s);')
                lines.append(line)
        lines.append('}')

    lines += ['} // namespace', 'const char* run_reset(Machine& s) {',
              '    for (;;) {', '        const char* stop;', '        switch (s.pc >> 9) {']
    lines += [f'        case {hx(page)}: stop = page_{page:x}(s); break;' for page in sorted(pages)]
    lines += ['        default: return "untranslated exception return target";', '        }',
              '        if (stop) return stop;', '    }', '}', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--dispatch-report', type=Path)
    parser.add_argument('--dispatch-trace', type=Path, help='optional stderr log with GA2_TRACE_DISPATCH enabled')
    parser.add_argument('--image', type=Path)
    parser.add_argument('--partitioned', action='store_true', help='emit smaller host functions')
    args = parser.parse_args()
    try:
        rom = load_program(args.zip)
        def words(start, end):
            return tuple(int.from_bytes(rom[i:i + 4], 'little') for i in range(start, end, 4))

        # Six-state mode table at 0x1024ec: (init handler, frame handler) pairs.
        # 0x100ae2 loads the init handler for the call at 0x100aea and stores
        # the frame handler at [R25+0x2ca0] for the calls at 0x100aec/0x100b0f.
        mode_table = words(0x1024ec, 0x1024ec + 6 * 8)
        # The indexed load immediately before CALL R3 selects from this
        # contiguous actor-state table, not just the states seen in replays.
        actor_states = words(0x09c1a4, 0x09c5a8)
        if (rom[0x064cbe:0x064cc7] != bytes.fromhex('63 c3 f3 a4 c1 09 00 e8 63')
                or rom[0x09c5a8:0x09c5ac] != bytes.fromhex('00 10 00 01')
                or any(not 0x060000 <= target < 0x140000 for target in actor_states)):
            raise ValueError('Unexpected GA2 actor-state table layout')

        # MOV.A disp32[PC], 2[R20] installs an object callback. Collect
        # sibling installs in the verified Scene 2 actor code ranges.
        object_installs = []
        for start, end in ((0x061fcd, 0x0624b6),  # post-Fin timed spawn handlers
                           (0x0672f3, 0x067dd7), (0x06e4ca, 0x06e800),
                           (0x07801f, 0x078174), (0x079124, 0x07923d), (0x07bf50, 0x07dcf6), (0x07eaf0, 0x081690), (0x067fee, 0x0689bd), (0x099fe4, 0x09a260), (0x069241, 0x0696a4), (0x06988c, 0x069a5e), (0x0743b2, 0x0744f8), (0x06be51, 0x06c0f9), (0x06d57d, 0x06d80b), (0x09b4d5, 0x09b68f), (0x06b936, 0x06be51), (0x06f26c, 0x06f5a8), (0x07638b, 0x076394), (0x06e105, 0x06e323), (0x083ffd, 0x084006), (0x08563e, 0x085a13), (0x068a5c, 0x068c1d), (0x068dd0, 0x068fae), (0x086e4e, 0x086ed3), (0x08b978, 0x08b981), (0x064f98, 0x0651dd), (0x06c999, 0x06ccb7), (0x09af67, 0x09b30a)):
            for match in re.finditer(rb'\x40\x80\xf2....\x14\x02', rom[start:end], re.S):
                pc = start + match.start()
                target = pc + int.from_bytes(match[0][3:7], 'little', signed=True)
                if not 0x060000 <= target < 0x09c1a4:
                    raise ValueError('Unexpected Scene 2 object callback address')
                object_installs.append(target)

        combat_handlers = words(0x092eb0, 0x092ec4)
        callbacks = {
            0x100aea: tuple(dict.fromkeys(mode_table[0::2])),
            0x100aec: tuple(dict.fromkeys(mode_table[1::2])),
            0x100b0f: tuple(dict.fromkeys(mode_table[1::2])),
            # CALL R10 after MOV.W [R19+],R10: walks a counted pointer list
            # (u16 count 10 at 0x137c50, then ten code pointers from 0x137c52).
            # Further lists in the same stream: (0x137c48, 2) observed at runtime;
            # (0x137c7c, 2), (0x137c8e, 9), (0x137cb4, 3) inferred from matching count headers.
            0x136c92: tuple(dict.fromkeys(
                words(0x137c48, 0x137c48 + 2 * 4) + words(0x137c52, 0x137c52 + 10 * 4)
                + words(0x137c7c, 0x137c7c + 2 * 4) + words(0x137c8e, 0x137c8e + 9 * 4)
                + words(0x137cb4, 0x137cb4 + 3 * 4))),
            # Game Assignments dispatch: nine menu row handlers.
            0x139444: tuple(words(0x139544, 0x139568)),
            0x138068: (0x1380b0, 0x1380d7, 0x1380fe, 0x138125, 0x138460, 0x138266, 0x138350, 0x138335, 0x1384b6, 0x13831a),
            0x132945: tuple(dict.fromkeys(GA2_OBJECT_CALLBACKS + tuple(object_installs))),
            # Timed post-Fin schedule selects a counted callback list.
            0x061f3e: post_fin_script_targets(rom),
            # Ship transition records: four halfwords followed by a callback; stop before 0xffff.
            0x070677: tuple(dict.fromkeys(words(p + 8, p + 12)[0]
                                         for p in range(0x070710, 0x070884, 12))),
            # Scene 5 scripts: trigger halfword and handler pointer, with
            # a standalone 0xffff halfword at the end of each list.
            0x06099b: tuple(words(p + 2, p + 6)[0]
                            for start, end in ((0x061156, 0x061162), (0x061164, 0x06118e),
                                               (0x061190, 0x0611ae), (0x0611b0, 0x0611c8),
                                               (0x0611ca, 0x0611fa), (0x0611fc, 0x06120e),
                                               (0x061210, 0x06122e))
                            for p in range(start, end, 6)),
            # Actor animation pointers in four contiguous ROM tables.
            0x06f776: tuple(dict.fromkeys(words(0x06fde3, 0x06fe83))),
            0x11c4ee: (0x073a89, 0x087f70),
            0x06d2a3: tuple(dict.fromkeys(words(0x06d45a, 0x06d51a))),
            0x092c1d: combat_handlers,
            # MOV.W indexed from the five-entry combat handler table before CALL R0.
            0x0716f1: combat_handlers,
            # Indexed handler pointers, including two record tables whose
            # first word is the callback and whose remaining words are data.
            0x064bfb: words(0x0667dc, 0x0667e8),
            0x068a55: tuple(dict.fromkeys(words(a, a + 4)[0] for a in (*range(0x068c48, 0x068cc0, 10),
                                               *range(0x06aa5c, 0x06aaa2, 10)))),
            0x068f1f: tuple(dict.fromkeys(words(a, a + 4)[0] for a in range(0x0690ac, 0x06911c, 14))),
            0x0717c4: words(0x07191a, 0x07192a),
            0x06a391: words(0x06a4bc, 0x06a4d4),
            0x06abf3: words(0x06ace8, 0x06acfc),
            0x07097b: words(0x070ce0, 0x070cf8),
            0x070d92: words(0x070f0e, 0x070f1a),
            0x0691f3: (0x069215, 0x069227, 0x0691fd),
            0x06c376: (0x084149,),
            # Keep separately observed targets outside the ROM table.
            0x064cc5: tuple(dict.fromkeys(actor_states + (0x09bf90, 0x06e4ca, 0x079146, 0x06e91c, 0x0675b6, 0x07c090, 0x06c819, 0x0676d0, 0x06dbf3, 0x06c63c, 0x06f6d6, 0x06f6e2, 0x06f6ee, 0x0726cf, 0x072490, 0x0724a5, 0x0724aa, 0x06cdf8, 0x09a4df, 0x06f6a8, 0x086f15, 0x0725ad, 0x07646e, 0x762a5, 0x72605, 0x6e933, 0x71392, 0x9a4a5, 0x06988c, 0x6c404, 0x6dafb, 0x6db67, 0x72646, 0x9a155, 0x6c0e4, 0x6af90, 0x7641b, 0x762c0, 0x725c4, 0x091ffb, 0x9a410, 0x9a4d5, 0x135219, 0x07923d, 0x07922c, 0x0762aa, 0x0762b5, 0x094d6c))),
            # 0x102858 observed after the post-Fin object callback.
            0x101056: (0x102858, 0x102a54, 0x102ab0, 0x104b7c, 0x103f89, 0x102905, 0x102947, 0x104042, 0x1040c5, 0x104e55, 0x10277d, 0x1027cc, 0x1040f9, 0x1041a6, 0x063176,
            # Further stage states stored into [R25+0x2d0c] by `44 80 f2 <disp32> 39 0c 2d` in 0x103a00-0x103f80.
            # 0x104aea observed at runtime (stored by 0x103d21); the rest are static-only.
            0x104aea, 0x104339, 0x1044a7, 0x104528, 0x104650, 0x1047e3, 0x1048e2, 0x10496a, 0x1049c0,
            0x104a44, 0x104b63, 0x104c3d, 0x104c71, 0x104ce4, 0x104e83),
        }
        coverage = {} if args.dispatch_report else None
        args.output.write_text(emit(rom, GA2_EXCEPTION_CONTINUATIONS,
                                    words(0x100100, 0x100114), callbacks,
                                    partitioned=args.partitioned, coverage=coverage), encoding='utf-8')
        if coverage is not None:
            sources = {0x064cc5: 'actor table 0x09c1a4 + observed states',
                       0x132945: 'object field +2; known callbacks and ROM installers',
                       0x0716f1: 'combat table 0x092eb0', 0x092c1d: 'combat table 0x092eb0'}
            observed = {}
            if args.dispatch_trace:
                for pc, target in re.findall(r'^GA2 dispatch (0x[0-9a-f]+) (0x[0-9a-f]+)$',
                                             args.dispatch_trace.read_text(errors='replace'), re.M):
                    observed.setdefault(int(pc, 16), set()).add(int(target, 16))
            for pc, site in coverage.items():
                site['source'] = sources.get(pc, 'configured call targets' if pc in callbacks else
                                             'instruction-specific lift rule' if site['targets'] else 'unresolved')
                site['observed'] = list(map(hex, sorted(observed.get(pc, ()))))
            args.dispatch_report.write_text(json.dumps({hex(pc): site for pc, site in sorted(coverage.items())},
                                                       indent=2) + '\n', encoding='utf-8')
        if args.image:
            args.image.write_bytes(rom)
    except (OSError, zipfile.BadZipFile, KeyError, ValueError) as error:
        parser.exit(1, f'recompile: {error}\n')


if __name__ == '__main__':
    main()
