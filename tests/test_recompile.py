import unittest

from tools import recompile as rc


class RecompileTests(unittest.TestCase):
    def test_cavern_extended_operands(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex('09 a0 f4 2a 39 50 ce 71 00'), 0),
                         (9, 's.write8(s.read32((s.r[25] + 0xffffce50u)) + 0x71u, 0x2au);'))
        self.assertEqual(rc.lift_instruction(bytes.fromhex('3b 20 14 46'), 0),
                         (4, 's.negate_half(0, s.read16((s.r[20] + 0x46u)));'))

    def test_dora_field_extended_operands(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex('b8 c0 14 34 ff 14 3c'), 0),
                         (7, 's.compare_byte(s.read8((s.r[20] + 0x3cu)), s.read8(s.read32((s.r[20] + 0x34u)) + 0xffffffu));'))
        self.assertEqual(rc.lift_instruction(bytes.fromhex('0c 62 8a'), 0),
                         (3, 's.r[2] = static_cast<std::int8_t>(s.read_byte_postincrement(10));'))

        self.assertEqual(rc.lift_instruction(bytes.fromhex('47 80 e7 14 3d'), 0),
                         (5, 's.write8((s.r[20] + 0x3du), !(s.psw & 9u));'))

    def test_compare_half_indexed_source_to_memory(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex('ba c0 c0 f2 9d 00 00 00 39 00 2d'), 0),
                         (11, 's.compare_half_values(s.read16((s.r[25] + 0x2d00u)), s.read16(0x9du + 2u * s.r[0]));'))

    def test_compare_half_register_to_immediate(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex("ba 01 f4 10 00"), 0),
                         (5, "s.compare_half_values(0x10u, s.r[1]);"))

    def test_search_byte_string(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex("58 b8 39 58 2e 08 60"), 0),
                         (7, "s.search_bytes((s.r[25] + 0x2e58u), 8, s.r[0]);"))

    def test_or_byte_register_to_memory(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex("88 09 14 5f"), 0),
                         (4, "s.or_byte_at((s.r[20] + 0x5fu), s.r[9]);"))

    def test_negate_byte_register(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex("39 40 60 39 41 61"), 0),
                         (3, "s.negate_byte(0, s.r[0]);"))

    def test_v25_check_loop_and_interrupt_enable(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex('84 2a e2'), 0),
                         (3, 's.add_word(10, 0x2u);'))
        self.assertEqual(rc.lift_instruction(bytes.fromhex('13 80 f4 00 00 04 00 f4 00 00 04 00'), 0),
                         (12, 's.psw = (s.psw & ~0x40000u) | 0x40000u;'))

    def test_post_poll_operand_forms(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex('09 60 15 ff 01'), 0),
                         (5, 's.set_byte(0, s.read8(s.read32((s.r[21] + 0xffffffffu)) + 0x1u));'))
        self.assertEqual(rc.lift_instruction(bytes.fromhex('38 80 f4 10 f3 07 00 d0 00'), 0),
                         (9, 's.not_byte_at(0xd00007u, 0x10u);'))

    def test_scaled_indexed_word_load(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex('2d 61 c1 f2 0a 1a 00 00'), 0),
                         (8, 's.r[1] = s.read32(0x1a0au + 4u * s.r[1]);'))

    def test_indirect_call_keeps_static_target_guard(self):
        rom = bytes.fromhex('e8 61')
        target, code, continuation = rc.lift_instruction(rom, 0, indirect_calls={0: 0x100cc4})
        self.assertEqual((target, continuation), (0x100cc4, (2, None)))
        self.assertIn('(s.r[1] & 0xffffffu) != 0x100cc4u', code)
        self.assertIn('s.push32(0x2u)', code)
        with self.assertRaises(rc.Unsupported):
            rc.lift_instruction(rom, 0)

    def test_autoindexing_during_video_init(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex('1b 41 ab'), 0),
                         (3, 's.store_predecrement_half(1, 11);'))
        self.assertEqual(rc.lift_instruction(bytes.fromhex('40 a0 f3 c0 2a 15 00 8a'), 0),
                         (8, 's.store_postincrement_word_value(0x152ac0u, 10);'))

    def test_indirect_call_through_work_ram(self):
        target, code, continuation = rc.lift_instruction(
            bytes.fromhex('e8 b9 a0 2c'), 0, indirect_calls={0: 0x100d04})
        self.assertEqual((target, continuation), (0x100d04, (4, None)))
        self.assertIn('s.read32(s.r[25] + 0x2ca0u)', code)
        self.assertIn('s.push32(0x4u)', code)

    def test_word_add_and_negative_branch(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex('84 3c f4 00 00 30 00'), 0),
                         (7, 's.add_word(28, 0x300000u);'))
        self.assertEqual(rc.lift_instruction(bytes.fromhex('78 c7 00'), 0),
                         (3, '', (0xc7, 's.psw & 2')))

    def test_courtyard_object_retry_indirect_jump(self):
        rom = bytearray(0x65056)
        rom[0x65054:0x65056] = bytes.fromhex('d6 70')  # JMP [R16]
        target, effects, *edges = rc.lift_instruction(rom, 0x65054)
        self.assertIsNone(target)
        self.assertEqual(effects, '')
        self.assertEqual(edges, [(0x64ead, '(s.r[16] & 0xffffffu) == 0x64eadu'),
                                 (0x64f31, '(s.r[16] & 0xffffffu) == 0x64f31u')])

    def test_character_combat_tail_allows_observed_third_target(self):
        for pc in (0x105315, 0x1087b3, 0x10b891, 0x10e6d5):
            rom = bytearray(pc + 2)
            rom[pc:] = bytes.fromhex('d6 6a')  # JMP [R10]
            _, _, *edges = rc.lift_instruction(rom, pc)
            self.assertIn((0x1187b0, '(s.r[10] & 0xffffffu) == 0x1187b0u'), edges)
            self.assertNotIn((0x107c36, '(s.r[10] & 0xffffffu) == 0x107c36u'), edges)

    def test_goah_combat_continuation_is_dispatched_and_installed(self):
        rom = bytearray(0x1117dc)
        rom[0x1117da:] = bytes.fromhex('d6 6c')  # JMP [R12]
        _, _, *edges = rc.lift_instruction(rom, 0x1117da)
        self.assertIn((0x1187c4, '(s.r[12] & 0xffffffu) == 0x1187c4u'), edges)
        self.assertIn(0x1187c4, rc.GA2_OBJECT_CALLBACKS)

    def test_goah_combat_state_table_is_bounded_and_validated(self):
        pc, base = 0x11884c, 0x119075
        rom = bytearray(base + 44 * 3)
        rom[pc:pc + 7] = bytes.fromhex('d7 c0 f2 29 08 00 00')
        for i in range(44):
            rom[base + i * 3] = 0x7a
        _, _, *edges = rc.lift_instruction(rom, pc)
        self.assertEqual(edges, [(base + i * 3, f's.r[0] == 0x{i * 3:x}u') for i in range(44)])
        rom[base + 5 * 3] = 0
        with self.assertRaises(rc.Unsupported):
            rc.lift_instruction(rom, pc)

    def test_goah_combat_character_tail_tables(self):
        rom = bytearray(0x119036)
        tables = {
            0x112384: (0x1052a2, 0x10873f, 0x10b81e, 0x10e662),
            0x112394: (0x10526c, 0x108704, 0x10b7e8, 0x10e62c),
            0x1123a4: (0x105260, 0x1086f8, 0x10b7dc, 0x10e620),
        }
        for base, targets in tables.items():
            for i, target in enumerate(targets):
                rom[base + 4 * i:base + 4 * i + 4] = target.to_bytes(4, 'little')
        for pc, base in ((0x118bda, 0x112394), (0x118e4d, 0x1123a4), (0x119034, 0x112384)):
            rom[pc - 8:pc] = bytes.fromhex('2d 60 c0 f3') + base.to_bytes(4, 'little')
            rom[pc:pc + 2] = bytes.fromhex('d6 60')
            _, _, *edges = rc.lift_instruction(rom, pc)
            self.assertEqual(edges, [(target, f'(s.r[0] & 0xffffffu) == {target:#x}u') for target in tables[base]])
            rom[pc - 1] ^= 1
            with self.assertRaises(rc.Unsupported):
                rc.lift_instruction(rom, pc)
            rom[pc - 1] ^= 1

    def test_goah_combat_signed_state_jump_table(self):
        pc, start, base = 0x118e72, 0x119075, 0x1190db
        rom = bytearray(start + 44 * 3)
        rom[pc:pc + 7] = bytes.fromhex('d7 c3 f2 69 02 00 00')
        for i in range(44):
            rom[start + i * 3] = 0x7a
        _, _, *edges = rc.lift_instruction(rom, pc)
        self.assertEqual(edges, [(start + i * 3, f's.r[3] == 0x{(start + i * 3 - base) & 0xffffffff:x}u') for i in range(44)])
        rom[start] = 0
        with self.assertRaises(rc.Unsupported):
            rc.lift_instruction(rom, pc)

    def test_stage4_enemy_activation_tail(self):
        pc = 0x134c18
        rom = bytearray(pc + 2)
        rom[pc:] = bytes.fromhex('d6 6a')  # JMP [R10]
        target, effects, *edges = rc.lift_instruction(rom, pc)
        self.assertIsNone(target)
        self.assertEqual(effects, '')
        self.assertIn((0x829b8, '(s.r[10] & 0xffffffu) == 0x829b8u'), edges)
        self.assertIn((0x8163a, '(s.r[10] & 0xffffffu) == 0x8163au'), edges)

    def test_post_fin_script_table_and_indirect_call(self):
        rom = bytearray(0x62700)
        rom[0x61ea2:0x61eac] = bytes.fromhex('40 80 f2 14 06 00 00 39 3c 2d')
        rom[0x61f3b:0x61f40] = bytes.fromhex('2d 6a 93 e8 6a')
        # A compact synthetic table exercises both single and paired lists.
        rom[0x6258e:0x62598] = bytes.fromhex('02 00 c3 22 06 00 cd 1f 06 00')
        for i, address in enumerate(range(0x624b6, 0x6258e, 6)):
            when = 0x142c if address == 0x62588 else i
            rom[address:address + 6] = when.to_bytes(2, 'little') + (0x6258e).to_bytes(4, 'little')
        targets = rc.post_fin_script_targets(rom)
        self.assertEqual(targets, (0x622c3, 0x61fcd))
        _, effects, *edges = rc.lift_instruction(rom, 0x61f3e, indirect_calls={0x61f3e: targets})
        self.assertIn('untranslated indirect call target', effects)
        self.assertIn((0x622c3, '(s.r[10] & 0xffffffu) == 0x622c3u'), edges)
        rom[0x6258e] = 3
        with self.assertRaisesRegex(ValueError, 'spawn list'):
            rc.post_fin_script_targets(rom)
        rom[0x61ea2] = 0
        with self.assertRaisesRegex(ValueError, 'dispatcher layout'):
            rc.post_fin_script_targets(rom)

    def test_post_fin_object_callback(self):
        pc = 0x132945
        rom = bytearray(pc + 3)
        rom[pc:] = bytes.fromhex('e8 94 02')  # JSR [R20+2]
        _, _, *edges = rc.lift_instruction(rom, pc, indirect_calls={pc: rc.GA2_OBJECT_CALLBACKS})
        self.assertIn((0x06ae3b, '(s.read32(s.r[20] + 0x2u) & 0xffffffu) == 0x6ae3bu'), edges)

    def test_stage4_post_pit_object_callback(self):
        pc = 0x132945
        rom = bytearray(pc + 3)
        rom[pc:] = bytes.fromhex('e8 94 02')  # JSR [R20+2]
        _, _, *edges = rc.lift_instruction(
            rom, pc, indirect_calls={pc: rc.GA2_OBJECT_CALLBACKS})
        for target in (0x70d9c, 0x70e5c, 0x70eee, 0x70a48, 0x70c03, 0x6aeaf, 0x8bdc1, 0x8be1f, 0x7016f, 0x702e4, 0x704d1):
            self.assertIn((target, f'(s.read32(s.r[20] + 0x2u) & 0xffffffu) == {target:#x}u'), edges)

        pc = 0x70da4
        rom = bytearray(pc + 13)
        rom[pc:] = bytes.fromhex('d7 c0 f2 07 00 00 00 7a 06 00 7a 1f 00')
        self.assertEqual(rc.lift_instruction(rom, pc)[2:],
                         ((0x70dab, 's.r[0] == 0x0u'), (0x70dae, 's.r[0] == 0x3u')))

    def test_compare_byte_immediate_deferred_destination(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex('b8 a0 e3 14 30 3d'), 0),
                         (6, 's.compare_byte(s.read8(s.read32((s.r[20] + 0x30u)) + 0x3du), 3);'))

    def test_stage4_ship_transition_table(self):
        pc = 0x70188
        data = bytes.fromhex('d7 c0 f2 07 00 00 00 7a 12 00 7a 6b 00 7a 81 00 '
                             '7a c7 00 7a 17 01 7a 40 01')
        rom = bytearray(pc) + data
        self.assertEqual(rc.lift_instruction(rom, pc)[2:],
                         tuple((pc + 7 + i, f's.r[0] == {i:#x}u') for i in range(0, 18, 3)))

    def test_indexed_jump_discovery_checks_table(self):
        rom = bytearray(0x130850)
        rom[0x13083b:0x130842] = bytes.fromhex('d7 c2 f2 07 00 00 00')
        rom[0x130842:0x130850] = bytes.fromhex('6a 02') * 7
        target, _, *edges = rc.lift_instruction(rom, 0x13083b)
        self.assertIsNone(target)
        self.assertEqual(edges, [(0x130842 + i, f's.r[2] == 0x{i:x}u') for i in range(0, 14, 2)])
        rom[0x13084e] = 0xff
        with self.assertRaises(rc.Unsupported):
            rc.lift_instruction(rom, 0x13083b)

    def test_compare_half_register_source_memory_destination(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex('ba 01 39 80 2c'), 0),
                         (5, 's.compare_half_values(s.read16((s.r[25] + 0x2c80u)), s.r[1]);'))

    def test_quick_register_masks(self):
        self.assertEqual(rc.lift_instruction(bytes.fromhex('ec ef'), 0),
                         (2, 's.push_multiple(0xfu);'))
        self.assertEqual(rc.lift_instruction(bytes.fromhex('e4 ef'), 0),
                         (2, 's.pop_multiple(0xfu);'))

    def test_dispatch_multiple_indirect_call_targets(self):
        target, code, *edges = rc.lift_instruction(
            bytes.fromhex('e8 6a'), 0, indirect_calls={0: (0x10, 0x20)})
        self.assertIsNone(target)
        self.assertEqual(edges, [(0x10, '(s.r[10] & 0xffffffu) == 0x10u'),
                                 (0x20, '(s.r[10] & 0xffffffu) == 0x20u'), (2, None)])
        self.assertIn('s.push32(0x2u)', code)

    def test_reset_mirror_and_jump(self):
        rom = bytearray(0x200000)
        rom[0xffff0:0xffff6] = bytes.fromhex('d6 f3 00 01 10 00')
        rom[0x100100:0x100104] = bytes.fromhex('2d 21 e8 ff')
        self.assertEqual(rc.lift_instruction(rom, rc.RESET)[0], 0x100100)
        source = rc.emit(rom)
        self.assertIn('s.r[1] = 0x8u;', source)
        self.assertIn('s.pc = 0x100103u;', source)
        self.assertIn('return "opcode 0xff";', source)

    def test_signed_pc_relative_address(self):
        rom = bytearray(0x20)
        rom[0x10:0x17] = bytes.fromhex('40 2a f2 fc ff ff ff')
        self.assertEqual(rc.lift_instruction(rom, 0x10), (0x17, 's.r[10] = 0xcu;'))

    def test_cycle_is_not_unrolled(self):
        rom = bytearray(0x100000)
        rom[0xffff0:0xffff6] = bytes.fromhex('d6 f3 f0 ff ff 00')
        source = rc.emit(rom)
        self.assertEqual(source.count('++s.executed;'), 1)
        self.assertIn('instruction budget exhausted', source)
        self.assertEqual(source.count('goto pc_fffff0;'), 2)

    def test_call_return_dispatch(self):
        rom = bytearray(0x200000)
        rom[0xffff0:0xffff6] = bytes.fromhex('48 f0 ff ff 00 00')
        rom[0xfffe0] = 0xca
        source = rc.emit(rom)
        self.assertIn('s.push32(0xfffff3u);', source)
        self.assertIn('goto pc_ffffe0;', source)
        self.assertIn('case 0xfffff3u: goto pc_fffff3;', source)
        self.assertIn('untranslated return target', source)

    def test_retis_continuation_and_immediate_width(self):
        rom = bytearray(0x200000)
        rom[0xffff0:0xffff8] = bytes.fromhex('fa e0 2d 20 f4 00 00 01')
        rom[0xffff8:0xffffa] = bytes.fromhex('00 ff')
        source = rc.emit(rom, {rc.RESET: 0xfffff2})
        self.assertIn('s.return_from_exception(0);', source)
        self.assertIn('case 0xfffff2u: goto pc_fffff2;', source)
        self.assertIn('s.r[0] = 0x10000u;', source)
        self.assertIn('goto pc_fffff9;', source)

    def test_boot_operand_forms(self):
        cases = (
            ('09 c0 8b 2a ff d9',
             '{ const auto value = s.read_byte_postincrement(11); s.write8((s.r[10] + 0xffffd9ffu), value); }'),
            ('2d 62 8a', 's.r[2] = s.read_word_postincrement(10);'),
            ('40 61 c1 f2 b7 20 00 00', 's.r[1] = 0x20b7u + 1u * s.r[1];'),
            ('d8 0a 20', 's.increment_byte_at((s.r[10] + 0x20u));'),
            ('a9 23 f4 fc', 's.shift_byte(3, -4);'),
            ('1b 80 f4 39 00 f3 0a 00 d0 00', 's.write16(0xd0000au, 0x39u);'),
            ('a2 80 f4 ff 0f f3 00 ff 31 00', 's.and_half_at(0x31ff00u, 0xfffu);'),
            ('ad 20 e8', 's.shift_word(0, 8);'),
            ('45 00 63', 's.exchange_word_at(0, s.r[3]);'),
            ('0b 21 f4 80', 's.set_half(1, 0x80u);'),
            ('9d 24 e4', 's.rotate_word(4, 4, true);'),
            ('2c 46 8b', 's.store_reversed_word(6, 11);'),
            ('40 66 c7 64', 's.r[6] = s.r[4] + 1u * s.r[7];'),
            ('3c 40 60', 's.not_word(0, s.r[0]);'),
            ('0b e0 93 92', 's.copy_byte_to_half_postincrement(19, 18);'),
            ('3a 09 72', 's.not_half_at(s.r[18], s.r[9]);'),
            ('58 88 73 89 72 89', 's.move_byte_string(s.r[19], s.r[9], s.r[18], s.r[9], false);'),
            ('1b 72 93', 's.load_postincrement_mov_half(19, 18);'),
            ('f0 39 10 33', 's.test_byte(s.read8((s.r[25] + 0x3310u)));'),
            ('5a 89 6a 28 f3 00 00 61 00 28',
             's.move_half_string(s.r[10], 40, 0x610000u, 40, true);'),
            ('ef 60', 's.push32(s.r[0]);'),
            ('e7 61', 's.r[1] = s.pop32();'),
            ('42 80 f3 16 f8 31 00 39 18 2c',
             's.write32((s.r[25] + 0x2c18u), 0x31f816u);'),
            ('47 80 e4 39 7b 2c', 's.write8((s.r[25] + 0x2c7bu), s.psw & 1u);'),
            ('ba 80 f3 f6 ff 09 00 39 04 33',
             's.compare_half_values(s.read16((s.r[25] + 0x3304u)), s.read16(0x9fff6u));'),
            ('1b 80 f3 f6 ff 09 00 39 04 33',
             's.write16((s.r[25] + 0x3304u), s.read16(0x9fff6u));'),
            ('2d 80 f4 00 01 00 00 39 80 33', 's.write32((s.r[25] + 0x3380u), 0x100u);'),
            ('2d e0 82 83', 's.copy_word_postincrement(2, 3);'),
            ('b2 60 82', 's.xor_half_postincrement(0, 2);'),
            ('ab 20 f4 ff', 's.shift_half(0, -1);'),
            ('a4 80 f4 ff 00 ff 00 6a', 's.and_word_at(s.r[10], 0xff00ffu);'),
            ('1d 80 f4 f1 00 14 16', 's.write32((s.r[20] + 0x16u), 0xf1u);'),
            ('f2 34 60 ff', 's.test_half(s.read16((s.r[20] + 0xffffff60u)));'),
            ('51 21 e3', 's.remainder_unsigned_byte(1, 3);'),
            ('8c 41 8a', 's.or_word_postincrement(1, 10);'),
            ('09 22 6d', 's.set_byte(2, s.read8(s.r[13]));'),
        )
        for encoded, statement in cases:
            with self.subTest(encoded=encoded):
                data = bytes.fromhex(encoded)
                self.assertEqual(rc.lift_instruction(data, 0), (len(data), statement))

    def test_dbr_emits_both_edges(self):
        rom = bytearray(0x200000)
        rom[0xffff0:0xffffb] = bytes.fromhex('09 e0 8a 8b c6 a1 fc ff fa 00 00')
        source = rc.emit(rom)
        self.assertIn('s.copy_postincrement(10, 11);', source)
        self.assertIn('if (--s.r[1] != 0) goto pc_fffff0;', source)
        self.assertIn('goto pc_fffff8;', source)
        self.assertEqual(source.count('pc_fffff0:'), 1)


if __name__ == '__main__':
    unittest.main()
