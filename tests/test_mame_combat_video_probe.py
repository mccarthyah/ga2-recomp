import hashlib
import json
from pathlib import Path
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from mame_hud_phase_probe import compare_frames
from mame_opening_differential import timelines


class CombatColorOffsetEvidenceTests(unittest.TestCase):
    def test_archived_replay_evidence(self):
        folder = ROOT / 'playtest-checkpoints/reference/mame2003-plus/combat-color-offset'
        manifest = json.loads((folder / 'manifest.json').read_text())
        for name, digest in manifest['artifact_sha256'].items():
            self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest)
        self.assertTrue(manifest['native_fade_checkpoint_before_and_after_equal'])
        with zipfile.ZipFile(folder / 'fade-frames.zip') as frames:
            ref = frames.read('mame-clean.ppm')
            self.assertEqual(compare_frames(frames.read('native-before.ppm'), ref)['mismatched_pixels'], 65396)
            self.assertEqual(compare_frames(frames.read('native-after.ppm'), ref)['mismatched_pixels'], 0)
        ram = json.loads((folder / 'ram-summary.json').read_text())
        replay = json.loads((folder / 'replay-summary.json').read_text())
        for case, totals in (('advance-fight', (897298, 32930)), ('advance-jump', (1183786, 61057))):
            rows = json.loads((folder / f'{case}-video-comparison.json').read_text())
            current = replay['cases'][case]['frames']
            self.assertEqual(len(rows), 60)
            self.assertEqual([sum(row[key]['mismatched_pixels'] for row in rows) for key in ('before', 'after')], list(totals))
            self.assertEqual([row['after']['mismatched_pixels'] for row in rows], [row['mismatched_pixels'] for row in current])
            self.assertEqual([row['offset'] for row in rows if row['after']['mismatched_pixels']], [130, 180])
            self.assertEqual(ram['cases'][case]['p1_mismatch_count'], 0)
            self.assertEqual(ram['cases'][case]['first_object_region_slot_mismatches'], {})
            native, reference = timelines(case, 3001, -576, 29)
            native_bytes = ''.join(','.join(map(str, row)) + '\n' for row in native).encode('ascii')
            reference_bytes = ('\n'.join(reference + ['0,0,0,0']) + '\n').encode('ascii')
            self.assertEqual(hashlib.sha256(native_bytes).hexdigest(), replay['cases'][case]['native_input_sha256'])
            self.assertEqual(hashlib.sha256(reference_bytes).hexdigest(), replay['cases'][case]['reference_input_sha256'])


if __name__ == '__main__':
    unittest.main()
