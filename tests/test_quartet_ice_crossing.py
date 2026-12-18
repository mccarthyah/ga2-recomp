import csv
import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from quartet_jump_timing import pad_words as quartet_words, p4_words, p4_lane_words
from quartet_single_jump import pad_words as single_words

CROSS = ROOT / 'playtest-checkpoints/quartet/ice-crossing'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class LedgeCrossingTests(unittest.TestCase):
    def test_timing_words(self):
        self.assertEqual(single_words(25, 4, 64, 25, 4), (1024, 0, 0, 66))
        self.assertEqual(single_words(29, 4, 64, 25, 4, True), (0, 0, 0, 64))
        self.assertEqual(p4_words(25, 64, 25, 0, 4), (1024, 0, 0, 66))
        self.assertEqual(p4_lane_words(3, 64, 16, 10, 5, 4), (1024, 0, 0, 16))
        self.assertEqual(p4_lane_words(15, 64, 16, 10, 5, 4), (1024, 0, 0, 66))
        self.assertEqual(quartet_words(10, 64, 10, 30, 0, 4, 2), (1090, 66, 64, 64))
        for pad in range(1, 5):
            for frame in range(180):
                words = single_words(frame, pad, 64, 25, 4)
                self.assertFalse(words[0] & 6144)
                self.assertFalse(any(word & 256 for word in words))
        with self.assertRaises(ValueError):
            single_words(0, 5, 64, 0, 4)

    def test_input_timeline_and_audit(self):
        initial = (CROSS / 'boot-to-52520-alt96.txt').read_bytes()
        self.assertEqual(sha(initial), '89d1174260877287fd16b7e657bd739a7effa49780e73b7063469ad41f667fb4')
        parts = sorted((CROSS / 'segments').glob('*.txt'))
        timeline = initial
        for part in parts:
            start, end = map(int, part.stem.split('-'))
            self.assertEqual(len(timeline.splitlines()), start)
            timeline += part.read_bytes()
            self.assertEqual(len(timeline.splitlines()), end)
            state = (CROSS / 'checkpoints' / f'{end}.state').read_bytes()
            self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
            self.assertEqual(int.from_bytes(state[17:21], 'little'), end)
            if end in (52700, 53240, 53440, 54040, 54740):
                suffix = {52700: 'p4', 53240: 'crossing', 53440: 'next', 54040: 'next', 54740: 'next'}[end]
                self.assertEqual(timeline, (CROSS / f'boot-to-{end}-{suffix}.txt').read_bytes())
                audit = json.loads((CROSS / f'probes/ledge{end}-{suffix}-audit.json').read_text())
                self.assertEqual(audit['final_state_sha256'], sha(state))
                self.assertEqual(audit['input_sha256'], sha(timeline))
                self.assertEqual((audit['magic_lock_frames'], audit['health_lock_frames'], audit['late_start_frames']), (0, 0, 0))
                self.assertEqual(audit['missing_player_slot_counts'], {'()': end - 3200})
        for frame, row in enumerate(timeline.splitlines(), 1):
            words = list(map(int, row.split(b',')))
            self.assertEqual(len(words), 4)
            self.assertFalse(words[0] & 6144, f'practice lock at {frame}')
            if frame >= 3201:
                self.assertFalse(any(word & 256 for word in words), f'late start at {frame}')

    def test_crossing_telemetry(self):
        trace = CROSS / 'traces/ledge53240-crossing-damage'
        damage = (trace / 'player-damage-bytes.bin').read_bytes()
        counters = (trace / 'player-counters.bin').read_bytes()
        self.assertEqual(len(damage), 53240 * 4)
        self.assertEqual(sha(damage), 'eb6d51c8107ebf282d21da05b023f8432bde867f6f7b4b7a7de9e94647e0834d')
        self.assertTrue(all(x > 0 for x in damage[3200 * 4:]))
        self.assertTrue(all(x == 2 for x in counters[3200 * 4:]))
        shadow = (CROSS / 'traces/ledge53240-crossing-shadow/shadow-y-u16le.bin').read_bytes()
        self.assertEqual(len(shadow), 53240 * 8)
        self.assertEqual(sha(shadow), '74943ae07bccf73eacc1163eaf1abe38487675a2b1d307435ee9d4dd5fa066ca')
        values = list(struct.iter_unpack('<4H', shadow))
        self.assertNotIn(65535, (y for row in values[3200:] for y in row))
        self.assertEqual([max(row[p] for row in values[3200:]) for p in range(4)], [1211, 1207, 1217, 1220])
        with (CROSS / 'traces/52521-53440-actors.csv').open(newline='') as f:
            actors = {int(row['frame']): row for row in csv.DictReader(f)}
        self.assertEqual(len(actors), 920)
        for frame, p in ((52554, 4), (52812, 3), (52940, 1), (53145, 2)):
            self.assertEqual(actors[frame][f'p{p}_action'], '24')
            self.assertGreater(int(actors[frame][f'p{p}_shadow_y']), 400)
        self.assertTrue(all(int(actors[53240][f'p{p}_shadow_y']) < 400 for p in range(1, 5)))

    def test_matrix_input_archives(self):
        folders = list((CROSS / 'matrices').iterdir())
        self.assertGreaterEqual(len(folders), 12)
        for folder in folders:
            summary = json.loads((folder / 'summary.json').read_text())
            with zipfile.ZipFile(folder / 'inputs.zip') as archive:
                self.assertEqual(set(archive.namelist()), {r['name'] + '.txt' for r in summary['results']})
                for row in summary['results']:
                    data = archive.read(row['name'] + '.txt')
                    self.assertEqual(len(data.splitlines()), summary['frames_per_case'])
                    self.assertEqual(sha(data), row['input_sha256'])


if __name__ == '__main__':
    unittest.main()
