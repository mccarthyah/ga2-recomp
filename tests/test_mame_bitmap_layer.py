import hashlib
import json
from pathlib import Path
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from mame_hud_phase_probe import compare_frames


class BitmapEvidenceTests(unittest.TestCase):
    def test_archived_interventions(self):
        folder = ROOT / 'playtest-checkpoints/reference/mame2003-plus/bitmap-layer'
        manifest = json.loads((folder / 'manifest.json').read_text())
        for name, digest in manifest['artifact_sha256'].items():
            self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest)
        patch = ROOT / 'tools/reference-patches/mame2003-ga2-bitmap-intervention.patch'
        self.assertEqual(hashlib.sha256(patch.read_bytes()).hexdigest(), manifest['patch_sha256'])
        summary = json.loads((folder / 'summary.json').read_text())
        checkpoint = ROOT / 'playtest-checkpoints/reference/mame2003-plus/render-controls/native-1558.state'
        self.assertEqual(hashlib.sha256(checkpoint.read_bytes()).hexdigest(), summary['native_checkpoint_sha256'])
        counts = (0, 12842, 8965, 4483, 8359, 12824, 13001, 0, 8761, 5774, 15516)
        with zipfile.ZipFile(folder / 'frames.zip') as frames:
            self.assertEqual(len(frames.namelist()), 33)
            with zipfile.ZipFile(ROOT / 'playtest-checkpoints/reference/mame2003-plus/hud-phase/frames.zip') as clean:
                self.assertEqual(frames.read('mame-0.ppm'), clean.read('mame/frame-004030.ppm'))
            for mode, old_count in enumerate(counts):
                ref = frames.read(f'mame-{mode}.ppm')
                row = summary['modes'][str(mode)]
                for label in ('old', 'new'):
                    self.assertEqual(compare_frames(frames.read(f'{label}-{mode}.ppm'), ref), row[label])
                self.assertEqual(row['old']['mismatched_pixels'], old_count)
                self.assertEqual(row['new']['mismatched_pixels'], 0)


if __name__ == '__main__':
    unittest.main()
