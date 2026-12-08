import hashlib
import json
from pathlib import Path
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from mame_hud_phase_probe import HEADER, compare_frames


class DisplayBlankEvidenceTests(unittest.TestCase):
    def test_archived_intervention(self):
        folder = ROOT / 'playtest-checkpoints/reference/mame2003-plus/display-blank'
        manifest = json.loads((folder / 'manifest.json').read_text())
        for name, digest in manifest['artifact_sha256'].items():
            self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest)
        patch = ROOT / 'tools/reference-patches/mame2003-ga2-display-blank-intervention.patch'
        self.assertEqual(hashlib.sha256(patch.read_bytes()).hexdigest(), manifest['patch_sha256'])
        summary = json.loads((folder / 'summary.json').read_text())
        with zipfile.ZipFile(folder / 'frames.zip') as frames:
            with zipfile.ZipFile(ROOT / 'playtest-checkpoints/reference/mame2003-plus/hud-phase/frames.zip') as clean:
                self.assertEqual(frames.read('mame-0.ppm'), clean.read('mame/frame-004030.ppm'))
            for mode in (0, 1):
                ref = frames.read(f'mame-{mode}.ppm')
                for label in ('old', 'new'):
                    self.assertEqual(compare_frames(frames.read(f'{label}-{mode}.ppm'), ref), summary['modes'][str(mode)][label])
                self.assertEqual(summary['modes'][str(mode)]['new']['mismatched_pixels'], 0)
            self.assertEqual(summary['modes']['1']['old']['mismatched_pixels'], 71425)
            self.assertEqual(frames.read('new-1.ppm'), HEADER + bytes(320 * 224 * 3))


if __name__ == '__main__':
    unittest.main()
