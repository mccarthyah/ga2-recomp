import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from mame_reference import checked_inputs


class ReferenceInputTests(unittest.TestCase):
    def check(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'inputs.txt'
            path.write_text(content, encoding='ascii')
            return checked_inputs(path)

    def test_valid_four_pad_arcade_controls(self):
        self.assertEqual(self.check('0,0,0,0\n768,64,2,4\n'), 2)

    def test_rejects_native_practice_render_and_service_flags(self):
        for value in (8, 1024, 2048, 4096, 8192, 16384):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.check(f'{value},0,0,0\n')

    def test_rejects_incomplete_or_invalid_words(self):
        for content in ('', '0\n', '0,0,0,0,0\n', '1,-1,0,0\n', '1,0,0,nope\n'):
            with self.subTest(content=content), self.assertRaises(ValueError):
                self.check(content)

    def test_experimental_reference_artifacts_are_exact(self):
        import hashlib
        import json
        root = Path(__file__).resolve().parents[1] / 'playtest-checkpoints/reference/mame2003-plus'
        state = (root / 'state-experiment/scene1-frame4000.state').read_bytes()
        self.assertEqual(hashlib.sha256(state).hexdigest(), '7c34464c56243a4580ad79076499e4c206a37307937cf9c6ea8262110f4b3a3c')
        meta = json.loads((root / 'state-experiment/resumed-run.json').read_text())
        self.assertEqual(meta['load_frame'], 4000)
        self.assertEqual(meta['load_state_sha256'], hashlib.sha256(state).hexdigest())
        attempt = root / 'stage4-attempt/forward-inputs.txt'
        self.assertEqual(checked_inputs(attempt), 22060)
        self.assertEqual(hashlib.sha256(attempt.read_bytes()).hexdigest(), 'd3978011733329202ee92ac097830e3b73d1d5e2a082c4902d67d49d3e654eb5')

    def test_video_state_experiment_provenance_and_frame_comparison(self):
        import hashlib
        import json
        from mame_video_state_probe import compare_frames
        root = Path(__file__).resolve().parents[1]
        patch = root / 'tools/reference-patches/mame2003-system32-video-state-experiment.patch'
        summary = json.loads((root / 'playtest-reports/mame-video-state-experiment.json').read_text())
        self.assertEqual(hashlib.sha256(patch.read_bytes()).hexdigest(), summary['patch_sha256'])
        directory = root / 'playtest-checkpoints/reference/mame2003-plus/video-state-experiment'
        for filename, key in (('scene1-4000.state', 'scene1_state_sha256'), ('combat-6000.state', 'combat_state_sha256')):
            self.assertEqual(hashlib.sha256((directory / filename).read_bytes()).hexdigest(), summary[key])
        self.assertTrue(summary['checks']['combat_final_state_identical'])
        for check in ('scene1_frames', 'combat_frames', 'patched_vs_clean_boot_frames'):
            self.assertEqual(summary['checks'][check]['mismatched'], [])
        with tempfile.TemporaryDirectory() as temp:
            a, b = Path(temp) / 'a', Path(temp) / 'b'
            a.mkdir(); b.mkdir()
            for frame in (5, 10):
                (a / f'frame-{frame:06}.ppm').write_bytes(b'frame')
                (b / f'frame-{frame:06}.ppm').write_bytes(b'frame' if frame == 5 else b'different')
            self.assertEqual(compare_frames(a, b, (5, 10)), [10])

    def test_checked_in_jump_and_control_differ_only_in_jump_window(self):
        root = Path(__file__).resolve().parents[1] / 'playtest-checkpoints/reference/mame2003-plus'
        jump = root / 'scene1-jump-inputs.txt'
        control = root / 'scene1-control-inputs.txt'
        self.assertEqual(checked_inputs(jump), 4060)
        self.assertEqual(checked_inputs(control), 4060)
        j = jump.read_text().splitlines()
        c = control.read_text().splitlines()
        self.assertEqual([i + 1 for i, (a, b) in enumerate(zip(j, c)) if a != b], list(range(4001, 4008)))
        self.assertTrue(all(j[i - 1] == '2,0,0,0' and c[i - 1] == '0,0,0,0' for i in range(4001, 4008)))


if __name__ == '__main__':
    unittest.main()
