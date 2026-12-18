import gzip
import hashlib
import json
from pathlib import Path
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from mame_hud_phase_probe import compare_frames


class RenderControlEvidenceTests(unittest.TestCase):
    def test_archived_controls_and_scroll_sample(self):
        folder = ROOT / 'playtest-checkpoints/reference/mame2003-plus/render-controls'
        manifest = json.loads((folder / 'manifest.json').read_text())
        for name, digest in manifest['artifact_sha256'].items():
            self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest)
        for name, digest in manifest['patch_sha256'].items():
            patch = ROOT / 'tools/reference-patches' / name
            self.assertEqual(hashlib.sha256(patch.read_bytes()).hexdigest(), digest)
        summary = json.loads((folder / 'summary.json').read_text())
        with zipfile.ZipFile(folder / 'control-frames.zip') as frames:
            with zipfile.ZipFile(ROOT / 'playtest-checkpoints/reference/mame2003-plus/hud-phase/frames.zip') as clean:
                self.assertEqual(frames.read('mame-0.ppm'), clean.read('mame/frame-004030.ppm'))
            for mode, base, count in ((1, 3, 1156), (2, 0, 8000), (4, 0, 7645), (5, 0, 7878)):
                ref = frames.read(f'mame-{mode}.ppm')
                row = summary['experiments'][str(mode)]
                self.assertEqual(compare_frames(ref, frames.read(f'mame-{base}.ppm')), row['reference_changed'])
                self.assertEqual(row['reference_changed']['mismatched_pixels'], count)
                for label in ('old', 'new'):
                    self.assertEqual(compare_frames(frames.read(f'{label}-{mode}.ppm'), ref), row[label])
                self.assertEqual(row['old']['mismatched_pixels'], count)
                self.assertEqual(row['new']['mismatched_pixels'], 0)
            self.assertEqual(compare_frames(frames.read('new-3.ppm'), frames.read('mame-3.ppm'))['mismatched_pixels'], 0)
        with zipfile.ZipFile(folder / 'scroll-sample-frames.zip') as frames:
            ref = frames.read('mame.ppm')
            self.assertEqual(compare_frames(frames.read('native.ppm'), ref)['mismatched_pixels'], 16794)
            self.assertEqual(compare_frames(frames.read('hybrid.ppm'), ref)['mismatched_pixels'], 0)
        for case, total in (('advance-fight', 972305), ('advance-jump', 969146)):
            rows = summary['scroll_windows'][case]
            self.assertEqual(len(rows), 36)
            self.assertEqual([row['native_frame'] for row in rows], list(range(1648, 1684)))
            self.assertEqual(sum(row['normal']['mismatched_pixels'] for row in rows), total)
            self.assertTrue(all(not row['hybrid']['mismatched_pixels'] for row in rows))
        trace = gzip.decompress((folder / 'reference-scroll-registers.txt.gz').read_bytes()).decode('ascii')
        self.assertIn('SCROLL n=4149 ac=4140 bg0=0000,0030', trace)
        self.assertIn('SCROLL n=4150 ac=4141 bg0=0000,0031', trace)


if __name__ == '__main__':
    unittest.main()
