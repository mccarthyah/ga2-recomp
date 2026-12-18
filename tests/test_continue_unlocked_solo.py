import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from continue_unlocked_solo import (LedgeJump, Policy, RUNNING_JUMP, SELECTION, boot_input,
                                    checkpoint_input, continue_input, scripted_mask)


class ContinueUnlockedSoloTests(unittest.TestCase):
    def test_boot_selection_and_no_practice_bits(self):
        for hero, (direction, count) in SELECTION.items():
            words = [boot_input(hero, i) for i in range(850)]
            self.assertEqual(words[:8], [512] * 8)
            self.assertEqual(sum(x == direction for x in words), count * 7)
            self.assertTrue(all(x == 256 for x in words[260:270]))
            self.assertTrue(all(not x & 6144 for x in words))

    def test_continue_schedule_stays_neutral_except_coin_and_start(self):
        words = [continue_input(i) for i in range(300)]
        self.assertEqual(set(words), {0, 256, 512})
        self.assertEqual(sum(x == 512 for x in words), 8)
        self.assertEqual(sum(x == 256 for x in words), 16)

    def test_longer_neutral_window_suppresses_directions(self):
        policy = Policy('dora', False, 'jump-up-right', neutral_frames=600, cooldown=900)
        state = SimpleNamespace(state=26)
        words = [policy.input(i, state) for i in range(630)]
        self.assertTrue(all(x in (0, 256, 512) for x in words[19:619]))
        self.assertTrue(words[619] & 64)
        self.assertEqual(policy.retries, [20])

    def test_first_loaded_frame_is_neutral_before_state_observation(self):
        policy = Policy('trix', False, 'right', hold_candidate_states=True)
        self.assertEqual(checkpoint_input(policy, 102000, None, True), 0)
        self.assertEqual(policy.retries, [])
        self.assertEqual(checkpoint_input(policy, 102001, SimpleNamespace(state=26), False), 0)
        self.assertTrue(checkpoint_input(policy, 102002, SimpleNamespace(state=1), False) & 64)

    def test_experimental_ledge_jump_lines_up_then_commits_once(self):
        jump = LedgeJump(160, 208)
        self.assertEqual(jump.input(0, None), 0)
        self.assertEqual(jump.input(1, SimpleNamespace(x=100, lane=250, state=1)), 96)
        self.assertEqual(jump.input(2, SimpleNamespace(x=160, lane=208, state=26)), 0)
        self.assertEqual(jump.input(3, SimpleNamespace(x=160, lane=208, state=1)), 66)
        self.assertEqual(jump.input(10, SimpleNamespace()), 66)
        self.assertEqual(jump.input(11, SimpleNamespace()), 64)
        self.assertEqual(jump.input(95, SimpleNamespace()), 64)
        self.assertIsNone(jump.input(96, SimpleNamespace()))

    def test_ledge_jump_can_hold_diagonal_during_launch_and_travel(self):
        jump = LedgeJump(160, 264, direction=96)
        self.assertEqual(jump.input(5, SimpleNamespace(x=160, lane=264, state=1)), 98)
        self.assertEqual(jump.input(13, SimpleNamespace()), 96)
        self.assertIsNone(jump.input(98, SimpleNamespace()))

    def test_running_jump_sequences_are_exact_and_unlocked(self):
        for hero, segments in RUNNING_JUMP.items():
            expected = [mask for duration, mask in segments for _ in range(duration)]
            self.assertEqual([scripted_mask(segments, i) for i in range(len(expected))], expected)
            self.assertIsNone(scripted_mask(segments, len(expected)))
            self.assertTrue(all(not word & 6144 for word in expected))
            policy = Policy(hero, False, 'running-jump', hold_candidate_states=True)
            self.assertEqual(policy.input(20, SimpleNamespace(state=26)), 0)
            self.assertEqual(policy.input(21, SimpleNamespace(state=1)), expected[0])
            self.assertEqual(policy.script_start, 21)

    def test_running_jump_lead_override_preserves_other_segments(self):
        policy = Policy('dora', False, 'running-jump', running_lead=21)
        self.assertEqual(policy.running_jump[0], RUNNING_JUMP['dora'][0])
        self.assertEqual(policy.running_jump[1], (21, 64))
        self.assertEqual(policy.running_jump[2:], RUNNING_JUMP['dora'][2:])
        self.assertEqual(RUNNING_JUMP['dora'][1], (51, 64))

    def test_explicit_combat_targets_and_attack_are_applied(self):
        state = SimpleNamespace(state=1, lane=200, objs={
            1: (0x64e51, 80, 100, 200, 0),
            8: (0x70f90, 160, 100, 200, 2),
            10: (0x72880, 20, 100, 200, 2),
        })
        policy = Policy('stern', False, 'aim', targets=(0x70f90,), only_targets=True,
                        aim_attack=3, aim_reach=24)
        mask = policy.input(24, state)
        self.assertEqual(mask & 64, 64)
        self.assertEqual(mask & 128, 0)
        self.assertEqual(mask & 3, 3)
        self.assertEqual(mask & 6144, 0)

    def test_aim_max_x_ignores_inaccessible_right_side_targets(self):
        state = SimpleNamespace(state=1, lane=240, objs={
            1: (0x64d1e, 278, 156, 240, 0),
            12: (0x7ee5d, 177, 172, 240, 1),
            18: (0x7ee5d, 311, 270, 240, 1),
        })
        default = Policy('trix', False, 'aim')
        clipped = Policy('trix', False, 'aim', aim_max_x=280)
        self.assertTrue(default.input(24, state) & 64)
        mask = clipped.input(24, state)
        self.assertTrue(mask & 128)
        self.assertFalse(mask & 64)
        self.assertFalse(mask & 6144)
        self.assertEqual(len(state.objs), 3)

    def test_courtyard_steering_uses_no_practice_locks(self):
        policy = Policy('goah', False, 'courtyard-boss', hold_candidate_states=True)
        state = SimpleNamespace(state=1, objs={})
        self.assertTrue(all(not policy.input(i, state) & 6144 for i in range(100)))
        self.assertEqual(policy.input(120, SimpleNamespace(state=26, objs={})), 0)

    def test_southward_experiments_never_add_practice_locks(self):
        for mode, direction in [('down', 16), ('down-right', 80)]:
            policy = Policy('goah', False, mode, hold_candidate_states=True)
            words = [policy.input(i, SimpleNamespace(state=1)) for i in range(50)]
            self.assertTrue(all((word & direction) == direction for word in words))
            self.assertTrue(all(not (word & 6144) for word in words))

    def test_leftward_jump_experiments_pulse_jump_without_practice_locks(self):
        state = SimpleNamespace(state=1)
        for mode, direction in [('jump-up-left', 160), ('jump-left', 128), ('jump-down-left', 144)]:
            policy = Policy('trix', False, mode, hold_candidate_states=True)
            words = [policy.input(i, state) for i in range(80)]
            self.assertEqual(words[:8], [direction | 2] * 8)
            self.assertEqual(words[8:], [direction] * 72)
            self.assertTrue(all(not (word & 6144) for word in words))

    def test_excluding_65_allows_mash_but_still_holds_26(self):
        policy = Policy('stern', False, 'mash-right', hold_candidate_states=True, candidate_states=(26,))
        grabbed = SimpleNamespace(state=65)
        self.assertEqual([policy.input(i, grabbed) for i in range(4)], [67, 64, 67, 64])
        self.assertEqual(policy.retries, [])
        self.assertEqual(policy.input(4, SimpleNamespace(state=26)), 0)
        for i in range(5, 24):
            policy.input(i, SimpleNamespace(state=26))
        self.assertEqual(policy.retries, [24])
        self.assertTrue(all(not policy.input(i, grabbed) & 6144 for i in range(24, 30)))

    def test_candidate_hold_stays_neutral_until_state_changes(self):
        policy = Policy('trix', False, 'right', hold_candidate_states=True)
        dead = SimpleNamespace(state=26)
        words = [policy.input(i, dead) for i in range(400)]
        self.assertTrue(all(x in (0, 256, 512) for x in words))
        self.assertEqual(policy.input(400, SimpleNamespace(state=1)) & 64, 64)
        self.assertEqual(policy.retries, [20])

    def test_candidate_retry_is_bounded_and_does_not_prove_a_continue(self):
        policy = Policy('stern', False, 'right')
        state = SimpleNamespace(state=26)
        words = [policy.input(i, state) for i in range(350)]
        self.assertEqual(policy.retries, [20])
        self.assertEqual(words[19], 512)
        self.assertTrue(all(not x & 6144 for x in words))
        self.assertTrue(all(x in (0, 256, 512) for x in words[19:319]))
        self.assertTrue(words[319] & 64)


if __name__ == '__main__':
    unittest.main()
