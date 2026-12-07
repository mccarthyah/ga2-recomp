import hashlib
import json
from pathlib import Path
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from mame_hud_phase_probe import compare_frames


class SpriteBufferEvidenceTests(unittest.TestCase):
    def test_archived_prototype_comparison(self):
        folder = ROOT / 'playtest-checkpoints/reference/mame2003-plus/sprite-buffer-experiment'
        manifest = json.loads((folder / 'manifest.json').read_text())
        for name, digest in manifest['files'].items():
            self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest)
        patch = ROOT / 'tools/reference-patches/native-sprite-buffer-experiment.patch'
        self.assertEqual(hashlib.sha256(patch.read_bytes()).hexdigest(), manifest['patch_sha256'])
        summary = json.loads((folder / 'summary.json').read_text())
        with zipfile.ZipFile(folder / 'frames.zip') as frames:
            for case, expected, same, regressions in [('advance-fight', 32930, 123907, 43),
                                                      ('advance-jump', 61057, 180009, 48)]:
                samples = summary['cases'][case]
                self.assertEqual(len(samples), 60)
                self.assertEqual(sum(s['old']['mismatched_pixels'] for s in samples), expected)
                self.assertEqual(sum(s['prototype_same_phase']['mismatched_pixels'] for s in samples), same)
                self.assertEqual(sum(not s['old']['mismatched_pixels'] and bool(s['prototype_same_phase']['mismatched_pixels'])
                                     for s in samples), regressions)
                self.assertEqual(sum(s['prototype']['mismatched_pixels'] for s in samples), 0)
                for sample in samples:
                    self.assertEqual(sample['prototype_frame'], sample['old_frame'] + 1)
                    if sample['offset'] not in (30, 130, 180):
                        continue
                    root = f'{case}/{sample["offset"]}'
                    reference = frames.read(root + '/reference.ppm')
                    self.assertEqual(compare_frames(frames.read(root + '/live.ppm'), reference), sample['old'])
                    self.assertEqual(compare_frames(frames.read(root + '/same-phase.ppm'), reference), sample['prototype_same_phase'])
                    self.assertEqual(compare_frames(frames.read(root + '/prototype.ppm'), reference), sample['prototype'])


if __name__ == '__main__':
    unittest.main()
