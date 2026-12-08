import gzip
import hashlib
import json
from pathlib import Path
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from mame_hud_phase_probe import CASE, HEADER, HUD_OFFSETS, STATE, WORK_START, compare_frames, modified_checkpoint


class HudPhaseTests(unittest.TestCase):
    def test_two_byte_checkpoint_intervention(self):
        state = STATE.read_bytes()
        reference = (CASE / 'mame.baseline.ram').read_bytes()
        modified = modified_checkpoint(state, reference)
        changed = [i for i, (a, b) in enumerate(zip(state, modified)) if a != b]
        self.assertEqual(changed, [WORK_START + i for i in HUD_OFFSETS])
        self.assertEqual([modified[i] for i in changed], [2, 9])
        for offset in HUD_OFFSETS:
            result = modified_checkpoint(state, reference, (offset,))
            self.assertEqual([i for i, (a, b) in enumerate(zip(state, result)) if a != b], [WORK_START + offset])
        with self.assertRaises(ValueError):
            modified_checkpoint(state, reference, (0x4a66,))
        with self.assertRaises(ValueError):
            modified_checkpoint(state[:-1], reference)
        with self.assertRaises(ValueError):
            modified_checkpoint(state, reference[:-1])

    def test_ppm_comparison(self):
        native = HEADER + bytes(320 * 224 * 3)
        other = bytearray(native)
        other[len(HEADER) + 3 * (12 * 320 + 210)] = 8
        other[len(HEADER) + 3 * (2 * 320 + 3) + 1] = 16
        result = compare_frames(native, bytes(other))
        self.assertEqual(result, {'mismatched_pixels': 2, 'outside_hud': 1, 'bounds': [3, 2, 210, 12], 'channel_error': 3})
        with self.assertRaises(ValueError):
            compare_frames(native, b'P6\n1 1\n255\nabc')
        with self.assertRaises(ValueError):
            compare_frames(native[:-1], native)

    def test_natural_alignment_without_checkpoint_edits(self):
        folder = ROOT / 'playtest-checkpoints/reference/mame2003-plus/opening-differential/natural-alignment'
        manifest = json.loads((folder / 'manifest.json').read_text())
        summary = json.loads((folder / 'video-summary.json').read_text())
        for name, digest in manifest['artifact_sha256'].items():
            self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest)
        for name, digest in manifest['patch_sha256'].items():
            self.assertEqual(hashlib.sha256((ROOT / 'tools/reference-patches' / name).read_bytes()).hexdigest(), digest)
        self.assertFalse(summary['state_was_edited'])
        self.assertEqual((summary['native_select_delay'], summary['natural_native_base']), (29, 1548))
        self.assertEqual(summary['natural_checkpoint_sha256'], manifest['artifact_sha256']['native-baseline-1548.state'])
        previous_manifest = json.loads((ROOT / 'playtest-checkpoints/reference/mame2003-plus/hud-phase/manifest.json').read_text())
        self.assertEqual(manifest['controls']['reference_traced_ram_sha256'], previous_manifest['trace_controls']['work_tracer_all_ram_sha256'])
        reference_zip = ROOT / 'playtest-checkpoints/reference/mame2003-plus/hud-phase/frames.zip'
        with zipfile.ZipFile(folder / 'native-video.zip') as native, zipfile.ZipFile(reference_zip) as reference:
            self.assertEqual(len(native.namelist()), 40)
            self.assertEqual(len(summary['frames']), 40)
            for row in summary['frames']:
                self.assertEqual(row['natural_native_frame'], row['native_frame'] + 29)
                a = native.read(f"frame-{row['natural_native_frame']:06}.ppm")
                b = reference.read(f"mame/frame-{row['mame_frame']:06}.ppm")
                self.assertEqual(compare_frames(a, b), row['natural'])
                self.assertEqual(row['natural']['mismatched_pixels'], 0)
        for name in ('p1', 'slot8', 'slot9'):
            self.assertEqual(summary['object_mismatch_offsets']['natural'][name], [])
        native_trace = gzip.decompress((folder / 'native-boot-trace.txt.gz').read_bytes()).decode('ascii')
        delayed_trace = gzip.decompress((folder / 'native-delayed-boot-trace.txt.gz').read_bytes()).decode('ascii')
        mame_trace = gzip.decompress((folder / 'mame-boot-trace.txt.gz').read_bytes()).decode('ascii')
        self.assertIn('HUDA pc=101f5f ac=319 addr=204a98 before=00 after=01', native_trace)
        self.assertIn('HUDA pc=101f5f ac=1320 addr=204a98 before=0000 data=0001 mask=ff00', mame_trace)
        def count_updates(trace, start, end):
            import re
            matches = re.findall(r'^HUDA pc=133ead ac=(\d+) addr=204a98 ', trace, re.MULTILINE)
            return sum(start <= int(ac) <= end for ac in matches)
        self.assertEqual(count_updates(native_trace, 319, 1839), 957)
        self.assertEqual(count_updates(delayed_trace, 319, 1868), 986)
        self.assertEqual(count_updates(mame_trace, 1320, 4010), 2126)

    def test_archived_frames_traces_and_samples(self):
        folder = ROOT / 'playtest-checkpoints/reference/mame2003-plus/hud-phase'
        summary = json.loads((folder / 'summary.json').read_text())
        manifest = json.loads((folder / 'manifest.json').read_text())
        for name, digest in manifest['artifact_sha256'].items():
            self.assertEqual(hashlib.sha256((folder / name).read_bytes()).hexdigest(), digest)
        for name, digest in manifest['patch_sha256'].items():
            self.assertEqual(hashlib.sha256((ROOT / 'tools/reference-patches' / name).read_bytes()).hexdigest(), digest)
        controls = manifest['trace_controls']
        self.assertEqual(hashlib.sha256((CASE / 'mame.baseline.ram').read_bytes()).hexdigest(), controls['work_tracer_baseline_sha256'])
        self.assertEqual(hashlib.sha256(gzip.decompress((CASE / 'mame.objects.gz').read_bytes())).hexdigest(),
                         controls['work_tracer_401_object_blocks_sha256'])
        for name in ('p1', 'slot8', 'slot9'):
            self.assertEqual((folder / f'{name}.bin').read_bytes(), (CASE / f'mame.{name}').read_bytes()[160:])
            self.assertEqual(summary['object_mismatch_offsets']['intervention'][name], [])
            self.assertEqual(summary['object_mismatch_offsets']['original'][name], [])
        total = 0
        controls = {label: json.loads((folder / f'{label}-summary.json').read_text())
                    for label in ('countdown', 'index')}
        control_totals = {'countdown': 0, 'index': 0}
        with zipfile.ZipFile(folder / 'frames.zip') as z:
            self.assertEqual(len(z.namelist()), 200)
            self.assertEqual(len(summary['frames']), 40)
            for offset, row in enumerate(summary['frames']):
                native, mame = row['native_frame'], row['mame_frame']
                self.assertEqual(mame, native + 2501)
                ref = z.read(f'mame/frame-{mame:06}.ppm')
                for label in ('original', 'intervention'):
                    data = z.read(f'native-{label}/frame-{native:06}.ppm')
                    result = compare_frames(data, ref)
                    self.assertEqual(result, row[label])
                    self.assertEqual(result['outside_hud'], 0)
                self.assertEqual(row['intervention']['mismatched_pixels'], 0)
                for label in ('countdown', 'index'):
                    record = controls[label]['frames'][offset]
                    self.assertEqual((record['native_frame'], record['mame_frame']), (native, mame))
                    data = z.read(f'native-{label}/frame-{native:06}.ppm')
                    result = compare_frames(data, ref)
                    self.assertEqual(result, record['intervention'])
                    self.assertEqual(result['outside_hud'], 0)
                    control_totals[label] += result['mismatched_pixels']
                total += row['original']['mismatched_pixels']
        self.assertEqual(total, 7347)
        self.assertEqual(control_totals, {'countdown': 7319, 'index': 1500})
        native_trace = (folder / 'native-write-trace.txt').read_text()
        reference_trace = (folder / 'mame-work-write-trace.txt').read_text()
        self.assertIn('HUDA pc=133ead ac=1840 addr=204a98 before=01 after=00', native_trace)
        self.assertIn('HUDA pc=133f29 ac=1840 addr=204a9c before=13 after=00', native_trace)
        self.assertIn('HUDA pc=133ead ac=4024 addr=204a98 before=0101 data=0000 mask=ff00', reference_trace)
        self.assertIn('HUDA pc=133f29 ac=4024 addr=204a9c before=000d data=000e mask=ff00', reference_trace)


if __name__ == '__main__':
    unittest.main()
