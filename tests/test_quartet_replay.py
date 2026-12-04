import hashlib
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from audit_quartet_replay import lock_flags, missing_player_slots
from quartet_pulse_sweep import pulse_pads
QUARTET = ROOT / 'playtest-checkpoints/quartet'


class QuartetReplayTests(unittest.TestCase):
    def test_lock_flags_are_independent_of_render_and_pad_bits(self):
        for bits, expected in ((0, (False, False)), (2048, (True, False)),
                               (4096, (False, True)), (6144, (True, True))):
            self.assertEqual(lock_flags(bits | 1024 | 65), expected)

    def test_slot_audit_reports_missing_not_present_slots(self):
        self.assertEqual(missing_player_slots('S 0 | 1:a:0:0:0:0 3:a:0:0:0:0 5:a:0:0:0:0 7:a:0:0:0:0'), ())
        self.assertEqual(missing_player_slots('S 0 | 1:a:0:0:0:0 7:a:0:0:0:0'), (3, 5))
        self.assertEqual(missing_player_slots('S 0 |'), (1, 3, 5, 7))
        with self.assertRaises(ValueError):
            missing_player_slots('S 0')

    def test_continuous_later_checkpoint_and_segments(self):
        settlement_to_ship = (QUARTET / 'settlement-to-ship-inputs.txt').read_bytes()
        far_bank = (QUARTET / 'settlement-to-forest-far-bank-inputs.txt').read_bytes()
        ship_to_postboss = (QUARTET / 'ship-to-postboss-inputs.txt').read_bytes()
        self.assertTrue(settlement_to_ship.startswith(far_bank))
        self.assertEqual(len(settlement_to_ship.splitlines()), 90995)
        self.assertEqual(len(far_bank.splitlines()), 15995)
        self.assertEqual(len(ship_to_postboss.splitlines()), 42720)
        combined = (QUARTET / 'boot-to-settlement-inputs.txt').read_bytes() + settlement_to_ship + ship_to_postboss
        self.assertEqual(hashlib.sha256(combined).hexdigest(),
                         '4c1d70076534fa78fd6297a7aceeceb4245bb2c012303c407c81dc418b69ab43')
        for frame, line in enumerate(combined.splitlines(), 1):
            words = [int(word) for word in line.split(b',')]
            self.assertEqual(len(words), 4, f'frame {frame}')
            self.assertEqual(words[0] & 6144, 6144, f'locks at frame {frame}')
            if frame >= 3201:
                self.assertFalse(any(word & 256 for word in words), f'Start at frame {frame}')
        for filename, frame, sha in [
            ('continuous-forest-far-bank.state', 163355, '82c9737e25b01d92b4ef7beaaa0d6a964725a228078cdc769e82f2f7afd8d51b'),
            ('continuous-courtyard.state', 181355, '1acb7e9ad973d0bf6bf4bc778b4f7f688612ae0d068a62c90201e72d81592743'),
            ('continuous-ship.state', 238355, '49fb5cd42cf29b606dc9f24735ad311dec33c0bc0326772391283eb00235fccc'),
            ('continuous-ship-interior.state', 259355, '5200644f35e71d27104452f4f2bc08af08094b430f0dde0d813feaa544476a78'),
            ('continuous-postboss-approach.state', 281075, '1d680bb5d36b238ff60e26dfaebe3d5415d6b40cf5575fba5b9ccab6065c564f'),
        ]:
            state = (QUARTET / filename).read_bytes()
            self.assertEqual(hashlib.sha256(state).hexdigest(), sha, filename)
            self.assertEqual(state[:17], b'GA2-WORLD-STATE-2', filename)
            self.assertEqual(int.from_bytes(state[17:21], 'little'), frame, filename)

    def test_continuous_boot_to_fin_route_integrity(self):
        names = ('boot-to-settlement-inputs.txt', 'settlement-to-ship-inputs.txt',
                 'ship-to-postboss-inputs.txt', 'postboss-to-stage5-inputs.txt',
                 'continuous-stage5-opening-to-arena-inputs.txt', 'continuous-arena-to-fin-inputs.txt')
        data = b''.join((QUARTET / name).read_bytes() for name in names)
        self.assertEqual(len(data.splitlines()), 369500)
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         '1c310a43ddc5011237e1f5e34622cec097ef4cd86d7d744e57e6c413f34f54dd')
        for frame, line in enumerate(data.splitlines(), 1):
            words = [int(word) for word in line.split(b',')]
            self.assertEqual(len(words), 4, f'frame {frame}')
            self.assertEqual(words[0] & 6144, 6144, f'locks at frame {frame}')
            if frame >= 3201:
                self.assertFalse(any(word & 256 for word in words), f'Start at frame {frame}')
        for filename, frame, sha in [
            ('continuous-hallway-regroup.state', 286000, 'c6653fb616acc2ec8810aae6643694faafdcfebb6740be61655789bfd89e1d16'),
            ('continuous-skeleton-room.state', 286400, '33472df11e1a2ca6c960cb1ca3e57327d04aae03b1176621cf47f330c223d87d'),
            ('continuous-stage5-opening.state', 302000, 'a3b84aea43f8bd3c7a8dccf1bf7625898945eb21652691b5da477240a55cc641'),
            ('continuous-stage5-storage.state', 315000, '0ffbf065eb9f9898b0e7f6be735e13bd80f42ce8c27ac68d532b2571ddb55532'),
            ('continuous-stage5-arena.state', 357000, '94fc0ef566a8526d35cf0c88e9df160af7e04964f4d596d026f40e1cf28cc755'),
            ('continuous-stage5-final-ship.state', 363000, '80373dd512632ee4b431047a6fb5b98cfbb349ed063652f89caf5be13544417b'),
            ('continuous-fin.state', 369500, '00576eb6b5a451cda43db53c97de2f318d2fefd38ff8d08417c8578f6092569d'),
        ]:
            state = (QUARTET / filename).read_bytes()
            self.assertEqual(hashlib.sha256(state).hexdigest(), sha, filename)
            self.assertEqual(state[:17], b'GA2-WORLD-STATE-2', filename)
            self.assertEqual(int.from_bytes(state[17:21], 'little'), frame, filename)

    def test_early_boss_route_and_candidate_traces(self):
        folder = QUARTET / 'early-boss'
        boot = (folder / 'boot-to-boss-13220.txt').read_bytes()
        reconstructed = (QUARTET / 'no-lock-progress/01-boot-to-3200.txt').read_bytes()
        segments = sorted((folder / 'segments').glob('*.txt'))
        reconstructed += b''.join(p.read_bytes() for p in segments[:5])
        self.assertEqual(boot, reconstructed)
        after_boss = (folder / 'boot-to-after-boss-18220.txt').read_bytes()
        self.assertEqual(after_boss, reconstructed + b''.join(p.read_bytes() for p in segments[5:]))
        self.assertEqual(len(after_boss.splitlines()), 18220)
        self.assertEqual(hashlib.sha256(after_boss).hexdigest(),
                         'b0204cafe29898415a082d37ec900a7bbfc6d827a2b2183d3f9eadb1fa30c42a')
        state_after = (folder / 'checkpoints/18220-after-boss.state').read_bytes()
        self.assertEqual(int.from_bytes(state_after[17:21], 'little'), 18220)
        self.assertEqual(hashlib.sha256(state_after).hexdigest(),
                         'b49b02500ad104862ef2dd13ac0b83b40a0f99351eecb346fadb0f9e9389c76b')
        later_trace = folder / 'traces/trace-18220'
        damage_after = (later_trace / 'player-damage-bytes.bin').read_bytes()
        counters_after = (later_trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage_after), 18220 * 4)
        self.assertEqual(len(counters_after), len(damage_after))
        self.assertEqual(hashlib.sha256(damage_after).hexdigest(),
                         '1ffbd7d4bc3998d9b8b33e5b1a784e12ba9f85e353cbee9ac7c7d0fa9d28ed3d')
        self.assertTrue(all(byte > 0 for byte in damage_after[3200 * 4:]))
        self.assertTrue(all(byte == 2 for byte in counters_after[3200 * 4:]))
        self.assertEqual(len(boot.splitlines()), 13220)
        self.assertEqual(hashlib.sha256(boot).hexdigest(),
                         'd8423770d14fb83cedf985ba2172708eabe1a8f1655a3ef5697b5e13ba7bec1f')
        for frame, line in enumerate(boot.splitlines(), 1):
            words = [int(word) for word in line.split(b',')]
            self.assertEqual(len(words), 4)
            self.assertEqual(words[0] & 6144, 0, f'lock at {frame}')
            if frame >= 3201:
                self.assertFalse(any(word & 256 for word in words), f'Start at {frame}')
        state = (folder / 'checkpoints/13220-boss.state').read_bytes()
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 13220)
        self.assertEqual(hashlib.sha256(state).hexdigest(),
                         'a6f1b99725ce868e58d22c489bb295003583bb77ec234449b94f01e5990abf9b')
        trace = folder / 'traces/trace-13220-pulse'
        damage = (trace / 'player-damage-bytes.bin').read_bytes()
        counters = (trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 13220 * 4)
        self.assertEqual(len(counters), len(damage))
        self.assertEqual(hashlib.sha256(damage).hexdigest(),
                         'ca3a89d83b0dd06461f9e8edce6dd3e40464d10876fd4c701706263a48b707fa')
        self.assertTrue(all(byte > 0 for byte in damage[3200 * 4:]))
        self.assertTrue(all(byte == 2 for byte in counters[3200 * 4:]))
        self.assertEqual(list(damage[-4:]), [6, 10, 4, 12])

    def test_tent_route_timelines_and_traces(self):
        folder = QUARTET / 'tent-search'
        prefix = (QUARTET / 'early-boss/boot-to-after-boss-18220.txt').read_bytes()
        prefix += (folder / 'segments/09-after-boss-to-18720.txt').read_bytes()
        cases = [
            ('jump', '8bd85fcd83b5cba4e1e3763f77ef1cf7ff0defdc67892578252c5c5dddab198b', 'c31508f00ab5c4f6a1ce5676ef376a1b41d1095a46e21a1b7769eb298c701925'),
            ('jumpattack', 'fd64ac944f12ec18aea341d0fa14230a1bd21d824bb57ddfe8d802ea81d0311e', '3b70aba063766fa63939cdd60fe1fa85604307374c67eaf2810a85548571d761'),
            ('synced', '5e2d46b145cb6b9a9b2b23bdf56eb37788f6909b408abb2bc1e28cf8d7379e81', 'c40ebfc4a91e9c755a3819eac17855c9813d103818a9d275d00ddead4efc8211'),
        ]
        for name, state_hash, trace_hash in cases:
            boot = (folder / f'boot-to-21720-{name}.txt').read_bytes()
            segment = (folder / f'segments/10-18720-to-21720-{name}.txt').read_bytes()
            self.assertEqual(boot, prefix + segment)
            self.assertEqual(len(boot.splitlines()), 21720)
            state = (folder / f'checkpoints/21720-{name}.state').read_bytes()
            self.assertEqual(int.from_bytes(state[17:21], 'little'), 21720)
            self.assertEqual(hashlib.sha256(state).hexdigest(), state_hash)
            damage = (folder / f'traces/{name}/player-damage-bytes.bin').read_bytes()
            counters = (folder / f'traces/{name}/player-counters.bin').read_bytes()
            self.assertEqual(len(damage), 21720 * 4)
            self.assertEqual(len(counters), len(damage))
            self.assertEqual(hashlib.sha256(damage).hexdigest(), trace_hash)
            self.assertTrue(all(byte > 0 for byte in damage[3200 * 4:]))
            self.assertTrue(all(byte == 2 for byte in counters[3200 * 4:]))

    def test_pulse_generator_reproduces_recorded_tent_case(self):
        rows = (QUARTET / 'tent-search/entrance-magic/d32-p40-w4-s0.txt').read_text().splitlines()
        self.assertEqual(len(rows), 3000)
        for frame, row in enumerate(rows):
            self.assertEqual(tuple(map(int, row.split(','))),
                             pulse_pads(frame, 32, 40, 4, 0, True, draw=frame == 2999))
        with self.assertRaises(ValueError):
            pulse_pads(0, 32, 4, 5, 0, False)

    def test_no_lock_smoke_is_derived_from_boot_inputs(self):
        smoke = (QUARTET / 'no-lock-smoke/boot-to-demo-inputs.txt').read_bytes()
        self.assertEqual(hashlib.sha256(smoke).hexdigest(),
                         'ecaf543f4fcae1b274b955486e2e307c091f828eed97707c2bf6a502b2320c07')
        rows = smoke.splitlines()
        original = (QUARTET / 'boot-to-settlement-inputs.txt').read_bytes().splitlines()[:16000]
        self.assertEqual(len(rows), 16000)
        for row, prior in zip(rows, original):
            actual = [int(word) for word in row.split(b',')]
            expected = [int(word) for word in prior.split(b',')]
            self.assertEqual(actual[0] & 6144, 0)
            self.assertEqual(actual[0] & ~7168, expected[0] & ~7168)
            self.assertEqual(actual[1:], expected[1:])
        state = (QUARTET / 'no-lock-smoke/demo.state').read_bytes()
        self.assertEqual(hashlib.sha256(state).hexdigest(),
                         'f65aee97b2b8d358fe8666c1911e6a24efc96d1c28e79bcdcc72cd7d2decf35c')
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 16000)

    def test_new_no_lock_forest_checkpoints_and_boss_trials(self):
        import json
        base = QUARTET / 'forest-next'
        segments = sorted((QUARTET / 'no-lock-progress').glob('0[1-3]-*.txt'))
        segments += sorted((QUARTET / 'rock-regroup').glob('0[1-4]-*.txt'))
        segments += [base / 'staggered-300/inputs.txt', base / 'aim-no-magic-29480/inputs.txt',
                     base / 'up-combat-31980/inputs.txt']
        data = b''.join(p.read_bytes() for p in segments)
        self.assertEqual(len(data.splitlines()), 31980)
        self.assertEqual(hashlib.sha256(data).hexdigest(), 'd9bd57be0cbaa58d5a237273dd7242332e698484d01ad3444478afd83ed5157f')
        for frame, row in enumerate(data.splitlines(), 1):
            words = [int(word) for word in row.split(b',')]
            self.assertEqual(len(words), 4)
            self.assertFalse(words[0] & 6144, f'locks at {frame}')
            if frame >= 3201:
                self.assertFalse(any(word & 256 for word in words), f'Start at {frame}')
        for frame, name in ((29480, 'aim-no-magic-29480'), (31980, 'up-combat-31980')):
            state = (base / name / 'checkpoint.state').read_bytes()
            audit = json.loads((ROOT / f'playtest-reports/quartet-{frame}-audit.json').read_text())
            self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
            self.assertEqual(int.from_bytes(state[17:21], 'little'), frame)
            self.assertEqual(hashlib.sha256(state).hexdigest(), audit['final_state_sha256'])
            self.assertEqual((audit['health_lock_frames'], audit['magic_lock_frames'], audit['late_start_frames']), (0, 0, 0))
            self.assertEqual(audit['missing_player_slot_counts'], {'()': frame - 3200})
        alternate = data.splitlines(keepends=True)[:29480]
        alternate = b''.join(alternate) + (base / 'up-jump-35480/inputs.txt').read_bytes()
        audit = json.loads((ROOT / 'playtest-reports/quartet-35480-audit.json').read_text())
        state = (base / 'up-jump-35480/checkpoint.state').read_bytes()
        self.assertEqual(len(alternate.splitlines()), 35480)
        self.assertEqual(hashlib.sha256(alternate).hexdigest(), audit['input_sha256'])
        self.assertEqual(hashlib.sha256(state).hexdigest(), audit['final_state_sha256'])
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 35480)
        self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))
        self.assertEqual(audit['missing_player_slot_counts'], {'()': 32280})
        for row in alternate.splitlines():
            words = [int(word) for word in row.split(b',')]
            self.assertFalse(words[0] & 6144)
        for name, digest in (('aim-jump', '3bae196f7c625628238e60e73b78b526b961757cc5d440e54c033127f108cd16'),
                             ('forward', '96ca74a3daf33a7320b0b524fc75b9b04667fffd36c5745522f007ef3811cebf'),
                             ('forward-jump', '80506ac5e2490635189b1e55dfb6f4771a56bfbd83794de95110e17120de9e97')):
            trial = (base / f'alternate-probes/{name}-inputs.txt').read_bytes()
            self.assertEqual(hashlib.sha256(trial).hexdigest(), digest)
            self.assertEqual(len(trial.splitlines()), 5000)
        for name, digest in (('aim', '13b654227a1e59945d76a5e56f74c7201f7ee5bc0f9a787628525fef9e909dac'),
                             ('forward', 'cbb488cba8bef21549052c502546ff9e81df4bc59456d8fe6f7512c2a95405a5'),
                             ('jump', '9c32aed83a97550942fce14f7acc16df704f1377a4dd5edc13269f908563d440')):
            trial = (base / f'boss-probes/{name}-inputs.txt').read_bytes()
            self.assertEqual(hashlib.sha256(trial).hexdigest(), digest)
            self.assertEqual(len(trial.splitlines()), 5000)
            for row in trial.splitlines():
                words = [int(word) for word in row.split(b',')]
                self.assertFalse(words[0] & 6144)
                self.assertFalse(any(word & 256 for word in words))

    def test_boot_stream_and_checkpoint_integrity(self):
        replay = (QUARTET / 'boot-to-settlement-inputs.txt').read_bytes()
        self.assertEqual(hashlib.sha256(replay).hexdigest(),
                         'a6d9aa6e7a7c140581cebb0393528ef39fadea6cb829dd7e009b77f660086b32')
        lines = replay.splitlines()
        self.assertEqual(len(lines), 147360)
        for frame, line in enumerate(lines, 1):
            words = [int(word) for word in line.split(b',')]
            self.assertEqual(len(words), 4, f'frame {frame}')
            self.assertEqual(words[0] & 6144, 6144, f'locks at frame {frame}')
            if frame >= 3201:
                self.assertFalse(any(word & 256 for word in words), f'Start at frame {frame}')
        state = (QUARTET / 'continuous-settlement.state').read_bytes()
        self.assertEqual(hashlib.sha256(state).hexdigest(),
                         'afbb8dc18fe30c7bbf924d569eebc809d1e231a2c75b8a605b39861598676e36')
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 147360)


if __name__ == '__main__':
    unittest.main()
