import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from quartet_action_probe import inputs_for
from quartet_damage_trace import COUNTER_OFFSETS, DAMAGE_OFFSETS, summarize
from quartet_counter_events import parse_event
from instrument_counter_decrement import instrument
from quartet_forest_sweep import cases

BASE = ROOT / 'playtest-checkpoints/quartet/forest-next'
REPORT = ROOT / 'playtest-reports'
EVIDENCE = REPORT / 'evidence/quartet-forest-sweep'


def digest(data):
    return hashlib.sha256(data).hexdigest()


class QuartetDamageTraceTests(unittest.TestCase):
    def test_trace_summary_validates_layout_and_frame_numbers(self):
        trace = bytes([1, 2, 3, 4, 1, 0, 3, 4, 5, 0, 3, 4])
        players = summarize(trace, 2)
        self.assertEqual(DAMAGE_OFFSETS, (0x10c, 0x24c, 0x38c, 0x4cc))
        self.assertEqual(players['1']['transitions'], [[1, 1], [3, 5]])
        self.assertEqual(players['2']['zero_frames_from_audit_start'], 2)
        for data, start in ((b'', 1), (b'123', 1), (trace, 0), (trace, 4)):
            with self.assertRaises(ValueError):
                summarize(data, start)

    def test_counter_instrumentation_checks_exact_generated_instruction(self):
        src = ('#include "machine.h"\npc_101642:\n    s.pc = 0x101642u;\n'
               '    if (s.poll_board_interrupt()) return resume_irq(s);\n'
               '    if (s.executed >= s.budget) return "instruction budget exhausted";\n'
               '    s.decrement_byte_at((s.r[21] + 0x30u));\n')
        self.assertIn('COUNTER_DEC', instrument(src))
        with self.assertRaises(ValueError):
            instrument(src.replace('0x30u', '0x31u'))
        self.assertEqual(parse_event('COUNTER_DEC 0020b530 2', 9086),
                         {'frame': 9086, 'address': '0x0020b530', 'old': 2})
        for bad in ('COUNTER_DEC nope 2', 'COUNTER_DEC 0020b530 256', 'COUNTER_DEC 0020b530 -1'):
            with self.assertRaises(ValueError):
                parse_event(bad, 1)
        from tools import recompile as rc
        self.assertEqual(rc.lift_instruction(bytes.fromhex('d0 15 30'), 0),
                         (3, 's.decrement_byte_at((s.r[21] + 0x30u));'))
        self.assertEqual(rc.lift_instruction(bytes.fromhex('f0 15 30'), 0),
                         (3, 's.test_byte(s.read8((s.r[21] + 0x30u)));'))
        self.assertEqual(rc.lift_instruction(bytes.fromhex('09 80 39 1b 33 15 30'), 0),
                         (7, 's.write8((s.r[21] + 0x30u), s.read8((s.r[25] + 0x331bu)));'))

    def test_action_pulses_are_paired_and_do_not_enable_locks(self):
        for action in range(4):
            rows = inputs_for(action, 20)
            self.assertEqual([row[0] & 3 for row in rows],
                             [action if i % 18 < 7 else 0 for i in range(20)])
            self.assertTrue(all(not row[0] & (6144 | 256) and row[1:] == (0, 0, 0) for row in rows))
            self.assertTrue(all(row[0] & 1024 for row in rows[:-1]))
            self.assertFalse(rows[-1][0] & 1024)
        with self.assertRaises(ValueError):
            inputs_for(4, 20)
        with self.assertRaises(ValueError):
            inputs_for(0, 0)

    def test_long_trace_matches_its_report_and_boot_segments(self):
        q = ROOT / 'playtest-checkpoints/quartet'
        parts = sorted((q / 'no-lock-progress').glob('0[1-3]-*.txt'))
        parts += sorted((q / 'rock-regroup').glob('0[1-4]-*.txt'))
        parts += [BASE / 'staggered-300/inputs.txt', BASE / 'aim-no-magic-29480/inputs.txt',
                  BASE / 'up-combat-31980/inputs.txt', BASE / 'forward-jump-35180/inputs.txt']
        inputs = b''.join(p.read_bytes() for p in parts)
        state = (BASE / 'forward-jump-35180/checkpoint.state').read_bytes()
        trace = (BASE / 'forward-jump-35180/player-damage-bytes.bin').read_bytes()
        summary = json.loads((REPORT / 'quartet-35180-damage-trace.json').read_text())
        audit = json.loads((REPORT / 'quartet-35180-audit.json').read_text())
        self.assertEqual(len(inputs.splitlines()), 35180)
        self.assertEqual(digest(inputs), summary['input_sha256'])
        self.assertEqual(digest(state), summary['checkpoint_sha256'])
        self.assertEqual(digest(trace), summary['trace_sha256'])
        self.assertEqual(len(trace), 35180 * 4)
        self.assertEqual(summarize(trace, 3201), summary['players'])
        self.assertEqual([summary['players'][str(p)]['zero_frames_from_audit_start'] for p in range(1, 5)],
                         [41, 111, 91, 91])
        self.assertEqual(audit['final_state_sha256'], digest(state))
        self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))

    def test_counter_trace_matches_the_independent_instruction_events(self):
        root = BASE / 'forward-jump-35180'
        counters = (root / 'player-counters.bin').read_bytes()
        damage = (root / 'player-damage-bytes.bin').read_bytes()
        summary = json.loads((REPORT / 'quartet-35180-counter-trace.json').read_text())
        events = json.loads((REPORT / 'quartet-35180-counter-events.json').read_text())
        self.assertEqual(COUNTER_OFFSETS, (0xb430, 0xb530, 0xb630, 0xb730))
        self.assertEqual(len(counters), 35180 * 4)
        self.assertEqual(digest(counters), summary['counter_trace_sha256'])
        self.assertEqual(digest(damage), summary['trace_sha256'])
        self.assertEqual(summarize(counters, 3201), summary['counters'])
        self.assertEqual(events['checkpoint_sha256'], summary['checkpoint_sha256'])
        self.assertEqual(events['input_sha256'], summary['input_sha256'])
        self.assertEqual(events['other_stderr'], [])
        self.assertEqual([(e['frame'], e['address'], e['old']) for e in events['events']],
                         [(9086, '0x0020b530', 2), (13935, '0x0020b730', 2),
                          (18370, '0x0020b430', 2), (20794, '0x0020b630', 2)])
        for event in events['events']:
            pad = COUNTER_OFFSETS.index(int(event['address'], 16) - 0x200000)
            frame = event['frame']
            self.assertEqual((counters[(frame - 2) * 4 + pad], counters[(frame - 1) * 4 + pad]), (2, 1))
            self.assertEqual((damage[(frame - 2) * 4 + pad], damage[(frame - 1) * 4 + pad]), (0, 24))
            for other in set(range(4)) - {pad}:
                self.assertEqual(counters[(frame - 2) * 4 + other], counters[(frame - 1) * 4 + other])

    def test_saved_paired_trials(self):
        result = json.loads((REPORT / 'quartet-action-controls-29480.json').read_text())
        self.assertEqual(result['frames'], 900)
        self.assertEqual(result['checkpoint_sha256'], digest((BASE / 'aim-no-magic-29480/checkpoint.state').read_bytes()))
        for trial in result['results']:
            action = trial['action']
            folder = BASE / f'action-controls-29480/{action}'
            inputs, state, trace = ((folder / name).read_bytes() for name in ('inputs.txt', 'end.state', 'damage-bytes.bin'))
            image = (EVIDENCE / f'action-{action}-30380.png').read_bytes()
            for data, key in ((inputs, 'input_sha256'), (state, 'state_sha256'), (trace, 'trace_sha256'),
                              (image, 'image_sha256')):
                self.assertEqual(digest(data), trial[key])
            self.assertEqual(summarize(trace, 1), trial['candidate_byte_transitions'])
            self.assertEqual(set(trace[0::4]), {10})
            expected = ''.join(','.join(map(str, row)) + '\n' for row in inputs_for(action, 900)).encode('ascii')
            self.assertEqual(inputs, expected)

    def test_saved_split_pad_regroup_trials(self):
        summary = json.loads((REPORT / 'quartet-regroup-31980.json').read_text())
        self.assertEqual(summary['checkpoint_sha256'], digest((BASE / 'up-combat-31980/checkpoint.state').read_bytes()))
        self.assertEqual((summary['checkpoint_frame'], summary['frames'], summary['locks']), (31980, 1200, 0))
        for entry in summary['results']:
            name = entry['name']
            inputs = (BASE / f'regroup-probes/{name}.txt').read_bytes()
            image = (EVIDENCE / f'regroup-{name}-33180.png').read_bytes()
            self.assertEqual(digest(inputs), entry['input_sha256'])
            self.assertEqual(digest(image), entry['image_sha256'])
            self.assertEqual(len(inputs.splitlines()), 1200)
            for row in inputs.splitlines():
                words = [int(word) for word in row.split(b',')]
                self.assertFalse(words[0] & 6144)
                self.assertFalse(any(word & 256 for word in words))

    def test_saved_forward_followups(self):
        summary = json.loads((REPORT / 'quartet-35180-followups.json').read_text())
        self.assertEqual(summary['checkpoint_sha256'], digest((BASE / 'forward-jump-35180/checkpoint.state').read_bytes()))
        self.assertEqual((summary['checkpoint_frame'], summary['frames'], summary['locks']), (35180, 4000, 0))
        self.assertEqual({entry['name'] for entry in summary['results']}, {'continue', 'up', 'aim', 'ground'})
        for entry in summary['results']:
            inputs = (BASE / f"forward-followups/{entry['name']}.txt").read_bytes()
            image = (EVIDENCE / f"followup-{entry['name']}-39180.png").read_bytes()
            self.assertEqual(digest(inputs), entry['input_sha256'])
            self.assertEqual(digest(image), entry['endpoint_image_sha256'])
            self.assertEqual(len(inputs.splitlines()), 4000)
            for row in inputs.splitlines():
                words = [int(word) for word in row.split(b',')]
                self.assertFalse(words[0] & 6144)
                self.assertFalse(any(word & 256 for word in words))
        for frame, expected in summary['continue_image_sha256'].items():
            self.assertEqual(digest((EVIDENCE / f'{int(frame):06}.png').read_bytes()), expected)

    def test_saved_26_policy_matrix(self):
        summary = json.loads((REPORT / 'quartet-forest-sweep-31980.json').read_text())
        self.assertEqual(summary['checkpoint_frame'], 31980)
        self.assertEqual(len(summary['results']), 26)
        self.assertEqual([(item['name'], item['arguments']) for item in summary['results']], cases())
        self.assertEqual(summary['checkpoint_sha256'], digest((BASE / 'up-combat-31980/checkpoint.state').read_bytes()))
        for item in summary['results']:
            name = item['name']
            inputs = (BASE / f'forest-sweep-31980/{name}.txt').read_bytes()
            image = (EVIDENCE / f'{name}-35180.png').read_bytes()
            self.assertEqual(digest(inputs), item['input_sha256'])
            self.assertEqual(digest(image), item['image_sha256'])
            self.assertEqual(len(inputs.splitlines()), 3200)
            for row in inputs.splitlines():
                words = [int(word) for word in row.split(b',')]
                self.assertEqual(len(words), 4)
                self.assertFalse(words[0] & 6144)
                self.assertFalse(any(word & 256 for word in words))
        chosen = next(item for item in summary['results'] if item['name'] == 'd64-a3')
        self.assertEqual(chosen['state_sha256'], digest((BASE / 'forward-jump-35180/checkpoint.state').read_bytes()))


if __name__ == '__main__':
    unittest.main()
