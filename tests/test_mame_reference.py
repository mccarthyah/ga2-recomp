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

    def test_waterfall_sound_bank_experiment_artifacts(self):
        import hashlib
        import json
        root = Path(__file__).resolve().parents[1]
        summary = json.loads((root / 'playtest-reports/mame-waterfall-state-experiment.json').read_text())
        checkpoints = root / 'playtest-checkpoints/reference/mame2003-plus/waterfall-state-experiment'
        for filename, key in (('video-only-18000.state', 'video_18000_state_sha256'),
                              ('video-and-sound-18000.state', 'combined_18000_state_sha256')):
            self.assertEqual(hashlib.sha256((checkpoints / filename).read_bytes()).hexdigest(), summary[key])
        patch = root / 'tools/reference-patches/mame2003-ga2-sound-bank-state-experiment.patch'
        self.assertEqual(hashlib.sha256(patch.read_bytes()).hexdigest(), summary['sound_patch_sha256'])
        self.assertEqual(summary['checks']['video_only_resumed_exit'], -11)
        self.assertEqual(summary['checks']['combined_resume_rgb_mismatched_frames'], [])
        self.assertEqual(summary['checks']['clean_vs_combined_rgb_mismatched_frames'], [])
        self.assertTrue(summary['checks']['final_serialized_states_equal'])
        self.assertEqual(summary['combined_final_original_sha256'], summary['combined_final_resumed_sha256'])

    def test_deeper_reference_attempt_inputs_are_qualified(self):
        import hashlib
        import json
        root = Path(__file__).resolve().parents[1] / 'playtest-checkpoints/reference/mame2003-plus/deeper-attempt'
        path = root / 'inputs.txt'
        self.assertEqual(checked_inputs(path), 38000)
        metadata = json.loads((root / 'run.json').read_text())
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), 'c6dcad1c648a32b16acf6f9962faa5d38e38b1e85ea58cbc56df6107470f28fb')
        self.assertEqual(metadata['input_sha256'], hashlib.sha256(path.read_bytes()).hexdigest())
        rows = path.read_bytes().splitlines(keepends=True)
        self.assertTrue(any(int(row.split(b',')[0]) & 256 for row in rows[30000:]))
        self.assertEqual(hashlib.sha256(b''.join(rows[:30000])).hexdigest(),
                         '9c4da1ea458780bb43a3b1e934da4ac9c555e35dbaf35e7abb69d35fe03329fe')
        for filename, expected in (('video-and-sound-30000.state', 'bf5c0a7850218280a9d970c568ef275d8bcdb6944f1ef7ddaf9d4fe3f3178b51'),
                                   ('video-and-sound-38000.state', 'ccdff1b66dab632f5966ce58a814e00f4dca7fc52d3b7a441754b5763a5998db'),
                                   ('continuation-48000/video-and-sound-48000.state', 'a33d82ec9f486bff81c4b8bf9a18ed163b0ec54499260aaf3e120b943db7bd83'),
                                   ('continuation-60000/video-and-sound-60000.state', '3a3853b6a0bbf5dda29ef9cef9796c78a2d8aef14c1d27f1a9ffdd0f22d48141')):
            self.assertEqual(hashlib.sha256((root / filename).read_bytes()).hexdigest(), expected)
        continuation = (root / 'continuation-48000/inputs.txt').read_bytes()
        self.assertEqual(len(continuation.splitlines()), 10000)
        full = path.read_bytes() + continuation
        self.assertEqual(hashlib.sha256(full).hexdigest(), 'c1b2a657c380626c3bb5446cedbb0319e5635abec41ed3783ec439741f381bc7')
        extended = json.loads((root / 'continuation-48000/run.json').read_text())
        self.assertEqual(extended['input_sha256'], hashlib.sha256(full).hexdigest())
        self.assertEqual(extended['frames'], 48000)
        next_segment = (root / 'continuation-60000/inputs.txt').read_bytes()
        self.assertEqual(len(next_segment.splitlines()), 12000)
        full += next_segment
        self.assertEqual(hashlib.sha256(full).hexdigest(), '15405bd158c57185ec091ad810628f3c73e915b46952f01dfeacc9d33e011ef4')
        final_meta = json.loads((root / 'continuation-60000/run.json').read_text())
        self.assertEqual(final_meta['input_sha256'], hashlib.sha256(full).hexdigest())
        self.assertEqual(final_meta['frames'], 60000)

    def test_waterfall_reference_attempt_has_restart_inputs(self):
        import hashlib
        import json
        root = Path(__file__).resolve().parents[1] / 'playtest-checkpoints/reference/mame2003-plus/waterfall-attempt'
        path = root / 'inputs.txt'
        self.assertEqual(checked_inputs(path), 20000)
        metadata = json.loads((root / 'run.json').read_text())
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), 'abd9102d9860bf3b361831346e0734982deee6e5f4d0a45d33e481efde841777')
        self.assertEqual(metadata['input_sha256'], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual((metadata['capture_from'], metadata['capture_every']), (12000, 2000))
        rows = path.read_text().splitlines()
        self.assertTrue(any(int(row.split(',')[0]) & 256 for row in rows[12000:]))

    def test_opening_comparison_inputs_and_p1_ram_comparison(self):
        from mame_opening_jump_compare import RAM_SIZE, compare_p1, make_inputs
        control = ['0,0,0,0'] * 4060
        inputs = make_inputs(control)
        self.assertEqual(len(inputs['native-jump']), 1600)
        self.assertEqual(len(inputs['mame-shifted']), 4100)
        for name, first in (('mame-same', 4021), ('mame-shifted', 4020)):
            self.assertEqual([i + 1 for i, (a, b) in enumerate(zip(inputs[name], inputs['mame-control']))
                              if a != b], list(range(first, first + 7)))
        self.assertEqual([i + 1 for i, (a, b) in enumerate(zip(inputs['native-jump'], inputs['native-control']))
                          if a != b], list(range(1521, 1528)))
        data = bytes(101 * RAM_SIZE)
        changed = bytearray(data)
        changed[20 * RAM_SIZE + 0xa0] = 1
        changed[21 * RAM_SIZE + 0x140] = 1  # Outside the P1 object.
        changed[18 * RAM_SIZE + 0xa0] = 1  # Outside the comparison interval.
        self.assertEqual(compare_p1(data, changed), [20])
        with self.assertRaises(ValueError):
            compare_p1(data[:-1], changed)
        with self.assertRaises(ValueError):
            make_inputs(control[:-1])

    def test_opening_alignment_artifacts_and_observed_input_timing(self):
        import hashlib
        import json
        root = Path(__file__).resolve().parents[1]
        base = root / 'playtest-checkpoints/reference/mame2003-plus/opening-alignment'
        summary = json.loads((root / 'playtest-reports/mame-opening-jump-comparison.json').read_text())
        patch = root / 'tools/reference-patches/mame2003-ga2-ram-telemetry-experiment.patch'
        self.assertEqual(hashlib.sha256(patch.read_bytes()).hexdigest(), summary['patch_sha256'])
        for name, expected in summary['sample_sha256'].items():
            self.assertEqual(hashlib.sha256((base / name).read_bytes()).hexdigest(), expected, name)
        for name, expected in summary['input_sha256'].items():
            self.assertEqual(hashlib.sha256((base / (name + '.txt')).read_bytes()).hexdigest(), expected, name)
        state = (base / 'native-baseline-1519.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 1519)
        self.assertEqual(hashlib.sha256(state).hexdigest(), summary['native_baseline_state_sha256'])
        native, mame = (base / 'native-baseline.ram').read_bytes(), (base / 'mame-baseline.ram').read_bytes()
        self.assertEqual(len(native), 0x10000)
        self.assertEqual(len(mame), 0x10000)
        self.assertEqual(native[0xa0:0x140], mame[0xa0:0x140])
        self.assertEqual(sum(a != b for a, b in zip(native, mame)), summary['checks']['baseline_work_ram_differing_bytes'])
        self.assertEqual((base / 'native-control.p1').read_bytes(), (base / 'mame-control.p1').read_bytes())
        self.assertEqual((base / 'native-jump.p1').read_bytes(), (base / 'mame-shifted.p1').read_bytes())
        self.assertNotEqual((base / 'native-jump.p1').read_bytes(), (base / 'mame-same.p1').read_bytes())
        for name, first in (('native-jump', 21), ('mame-same', 22), ('mame-shifted', 21)):
            sample = (base / (name + '.ac14')).read_bytes()
            self.assertEqual(len(sample), 82)
            self.assertEqual([19 + i for i, value in enumerate(sample) if value & 0x20], list(range(first, first + 7)))
        self.assertEqual(summary['checks']['clean_vs_telemetry_rgb_mismatched_frames'], [])

    def test_audio_trace_index_validation_and_comparison(self):
        from mame_audio_state_probe import audio_summary, compare_blocks, read_audio
        with tempfile.TemporaryDirectory() as temporary:
            pcm, index = Path(temporary) / 'audio.pcm', Path(temporary) / 'audio.index'
            pcm.write_bytes(bytes(range(12)))
            index.write_text('10 2\n11 0\n12 1\n', encoding='ascii')
            blocks = read_audio(pcm, index, 10, 12)
            self.assertEqual([len(block) for block in blocks], [8, 0, 4])
            self.assertEqual(compare_blocks(blocks, [blocks[0], b'', b'xxxx'], 10), [12])
            self.assertEqual(audio_summary(blocks)['stereo_samples'], 3)
            for text in ('10 2\n12 0\n12 1\n', '10 2\n11 -1\n12 1\n',
                         '10 2\n11 0\n12 2\n', '10 2\n11 0\n12 0\n'):
                index.write_text(text, encoding='ascii')
                with self.assertRaises(ValueError):
                    read_audio(pcm, index, 10, 12)
        with self.assertRaises(ValueError):
            compare_blocks([b''], [], 10)

    def test_audio_state_evidence_and_checkpoints(self):
        import hashlib
        import json
        root = Path(__file__).resolve().parents[1]
        report = root / 'playtest-reports'
        before = json.loads((report / 'mame-waterfall-audio-before.json').read_text())
        self.assertEqual(before['checks']['save_vs_resume_mismatched_frames'], list(range(18001, 18066)))
        self.assertEqual(before['checks']['save_vs_no_save_mismatched_frames'], [])
        self.assertEqual(before['checks']['clean_vs_patched_mismatched_frames'], [])
        patch = root / 'tools/reference-patches/mame2003-rf5c68-enable-state-experiment.patch'
        patch_hash = hashlib.sha256(patch.read_bytes()).hexdigest()
        states = root / 'playtest-checkpoints/reference/mame2003-plus/audio-state-experiment'
        for frame, name in ((6000, 'mame-audio-6000-after.json'),
                            (18000, 'mame-waterfall-audio-after.json'),
                            (48000, 'mame-audio-48000-after.json')):
            summary = json.loads((report / name).read_text())
            self.assertEqual(summary['pcm_patch_sha256'], patch_hash)
            self.assertEqual(summary['frames'], {'save': frame, 'first': frame + 1, 'last': frame + 500})
            self.assertTrue(all(not mismatch for mismatch in summary['checks'].values()))
            self.assertEqual(len({entry['pcm_sha256'] for entry in summary['captures'].values()}), 1)
            self.assertTrue(all(entry['stereo_samples'] == 400000 for entry in summary['captures'].values()))
            self.assertEqual(len(set(summary['endpoint_ppm_sha256'].values())), 1)
            self.assertEqual(hashlib.sha256((states / f'video-sound-pcm-{frame}.state').read_bytes()).hexdigest(),
                             summary['state_sha256'])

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
