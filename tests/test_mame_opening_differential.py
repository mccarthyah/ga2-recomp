import gzip
import hashlib
import json
import sys
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from mame_opening_differential import MAME_BASE, NATIVE_BASE, RAM_SIZE, analyze, timelines


class OpeningDifferentialTests(unittest.TestCase):
    def test_input_timing_and_neutral_baseline(self):
        native, mame = timelines('jump', 100)
        self.assertEqual(len(native), NATIVE_BASE + 99)
        self.assertEqual(len(mame), MAME_BASE + 99)
        self.assertEqual([i + 1 for i, row in enumerate(native) if row[0] & 2], list(range(1521, 1528)))
        self.assertEqual([i + 1 for i, row in enumerate(mame) if int(row.split(',')[0]) & 2], list(range(4020, 4027)))
        right, reference = timelines('right', 250, -576)
        self.assertEqual([i + 1 for i, row in enumerate(right) if row[0] & 64], list(range(1521, 1721)))
        self.assertEqual([i + 1 for i, row in enumerate(reference) if int(row.split(',')[0]) & 512], list(range(1225, 1235)))
        self.assertEqual([i + 1 for i, row in enumerate(reference) if int(row.split(',')[0]) & 256], list(range(1325, 1335)))
        with self.assertRaises(ValueError):
            timelines('jump', 2)
        with self.assertRaises(ValueError):
            timelines('jump', 100, -1001)

    def test_first_mismatch_and_scope(self):
        baseline = bytes(RAM_SIZE * 4)
        other = bytearray(baseline)
        other[RAM_SIZE + 0x5a0] = 7  # object slot 8 at second sample
        other[2 * RAM_SIZE + 0xa0] = 9  # P1 at third sample
        other[3 * RAM_SIZE + 0x140] = 8  # outside P1 at fourth sample
        result = analyze(baseline, other, 4)
        self.assertTrue(result['baseline_p1_equal'])
        self.assertEqual(result['first_slot_mismatch_offsets'], {'8': 1, '9': None})
        self.assertEqual(result['p1_mismatch_offsets'], [2])
        self.assertEqual(result['first_p1_difference']['native_frame'], 1521)
        self.assertEqual(result['first_p1_difference']['mame_frame'], 4021)
        self.assertEqual(result['first_p1_difference']['p1_differences'],
                         [{'address': '0x2000a0', 'native': 0, 'mame': 9}])
        with self.assertRaises(ValueError):
            analyze(baseline[:-1], other, 4)

    def test_archived_comparisons_and_object_regions(self):
        root = ROOT / 'playtest-checkpoints/reference/mame2003-plus/opening-differential'
        for experiment, shift in (('unaligned', 0), ('aligned-controls', -576), ('aligned-advance', -576)):
            folder = root / experiment
            meta = json.loads((folder / 'summary.json').read_text())
            self.assertEqual(meta['reference_coin_start_shift'], shift)
            count = meta['sample_frames']
            for name, result in meta['cases'].items():
                case = folder / name
                for side in ('native', 'mame'):
                    data = (case / f'{side}-input.txt').read_bytes()
                    self.assertEqual(hashlib.sha256(data).hexdigest(), result[f'{side}_input_sha256'])
                    for part in ('p1', 'slot8', 'slot9', 'baseline.ram', 'objects.gz'):
                        data = (case / f'{side}.{part}').read_bytes()
                        self.assertEqual(hashlib.sha256(data).hexdigest(), result['sample_sha256'][f'{side}.{part}'])
                native_p1, mame_p1 = ((case / f'{side}.p1').read_bytes() for side in ('native', 'mame'))
                self.assertEqual(len(native_p1), 160 * count)
                self.assertEqual(len(mame_p1), 160 * count)
                mismatch = [i for i in range(count) if native_p1[i * 160:(i + 1) * 160] != mame_p1[i * 160:(i + 1) * 160]]
                self.assertEqual(mismatch, result['p1_mismatch_offsets'])
                self.assertEqual(len(mismatch), result['p1_mismatch_count'])
                slots = {}
                with gzip.open(case / 'native.objects.gz', 'rb') as a, gzip.open(case / 'mame.objects.gz', 'rb') as b:
                    for frame in range(count):
                        x, y = a.read(255 * 160), b.read(255 * 160)
                        self.assertEqual((len(x), len(y)), (255 * 160, 255 * 160))
                        self.assertEqual(x[:160], native_p1[frame * 160:(frame + 1) * 160])
                        self.assertEqual(y[:160], mame_p1[frame * 160:(frame + 1) * 160])
                        for slot in range(255):
                            if str(slot) not in slots and x[slot * 160:(slot + 1) * 160] != y[slot * 160:(slot + 1) * 160]:
                                slots[str(slot)] = frame
                    self.assertEqual(a.read(1), b'')
                    self.assertEqual(b.read(1), b'')
                self.assertEqual(slots, result['first_object_region_slot_mismatches'])
                if shift == -576:
                    self.assertEqual(result['baseline_work_ram_differing_bytes'], 58)
                    self.assertEqual(mismatch, [])
                    self.assertEqual(slots, {'118': 0})
                    native = (case / 'native.baseline.ram').read_bytes()
                    mame = (case / 'mame.baseline.ram').read_bytes()
                    self.assertEqual(native[0xad00:0xad02], mame[0xad00:0xad02])
                    self.assertEqual((native[0xac30:0xac34], mame[0xac30:0xac34]),
                                     (bytes.fromhex('05000000'), bytes.fromhex('16000000')))
                else:
                    self.assertEqual(result['baseline_work_ram_differing_bytes'], 128)
                    self.assertEqual((slots['8'], slots['0']), (88, 108))

    def test_diagnostic_intervention_and_clean_reference_evidence(self):
        root = ROOT / 'playtest-checkpoints/reference/mame2003-plus/opening-differential'
        d = root / 'diagnostics'
        summary = json.loads((d / 'summary.json').read_text())
        for name, expected in summary['sample_sha256'].items():
            self.assertEqual(hashlib.sha256((d / name).read_bytes()).hexdigest(), expected)
        for name, expected in summary['patch_sha256'].items():
            self.assertEqual(hashlib.sha256((ROOT / 'tools/reference-patches' / name).read_bytes()).hexdigest(), expected)
        for slot in (0, 8, 9):
            variant = (d / f'native-intervention.slot{slot}').read_bytes()
            self.assertEqual(len(variant), 401 * 160)
            for label, side in (('reference', 'mame'), ('native', 'native')):
                part = 'p1' if slot == 0 else f'slot{slot}'
                other = (root / 'unaligned/right' / f'{side}.{part}').read_bytes()
                diff = [i for i in range(401) if variant[i * 160:(i + 1) * 160] != other[i * 160:(i + 1) * 160]]
                self.assertEqual(summary['comparisons'][f'slot{slot}_vs_{label}'],
                                 {'first_mismatch': diff[0] if diff else None, 'mismatch_count': len(diff)})
        self.assertEqual(summary['comparisons']['slot0_vs_reference']['first_mismatch'], 306)
        state = (ROOT / 'playtest-checkpoints/reference/mame2003-plus/opening-alignment/native-baseline-1519.state').read_bytes()
        sound_start = 17 + 4 + 32 * 4 + 29 * 4 + 0x10000
        self.assertEqual(state[sound_start + 0x1f10:sound_start + 0x1f14], bytes.fromhex('1e000000'))
        sound = json.loads((d / 'sound-shared-summary.json').read_text())
        for name, expected in sound['sample_sha256'].items():
            self.assertEqual(hashlib.sha256((d / name).read_bytes()).hexdigest(), expected)
        for name, expected in sound['patch_sha256'].items():
            self.assertEqual(hashlib.sha256((ROOT / 'tools/reference-patches' / name).read_bytes()).hexdigest(), expected)
        native_trace = (d / 'native-sound-shared-trace.txt').read_text()
        mame_trace = (d / 'mame-sound-shared-trace.txt').read_text()
        self.assertIn('SOUND R pc=1015fc ac=316 addr=701f10 val=05', native_trace)
        self.assertIn('SOUND V60R pc=1015fc ac=1317 offset=1f10 val=0016', mame_trace)
        self.assertIn('SOUND V60W pc=100775 ac=1302 offset=1f10 val=0016', mame_trace)
        self.assertEqual(sum('SOUND Z80W ' in line for line in mame_trace.splitlines()), sound['reference_z80_writes_to_watched_region'])
        video = json.loads((d / 'clean-telemetry-summary.json').read_text())
        self.assertEqual(video['mismatched_frames'], [])
        archive = d / 'clean-aligned-rgb.zip'
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), video['archive_sha256'])
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(set(z.namelist()), set(video['rgb_sha256']))
            for name, digest in video['rgb_sha256'].items():
                self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), digest)


if __name__ == '__main__':
    unittest.main()
