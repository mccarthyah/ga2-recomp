import hashlib
import json
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from check_coop_controls import control_words
from probe_coop_progress import aim
from quartet_lock_ablation import LOCK_MODES, rewrite_words


class QuartetAblationTests(unittest.TestCase):
    def test_rewrite_keeps_physical_inputs_and_applies_each_lock(self):
        for locks in LOCK_MODES.values():
            self.assertEqual(rewrite_words('7233,1,2,4', locks, False), (1024 | locks | 65, 1, 2, 4))
            self.assertEqual(rewrite_words('7233,1,2,4', locks, True), (locks | 65, 1, 2, 4))
        with self.assertRaises(ValueError):
            rewrite_words('0,0,0,0', 1, False)
        with self.assertRaises(ValueError):
            rewrite_words('0,0,0', 0, False)

    def test_control_masks_and_validation(self):
        for locks in LOCK_MODES.values():
            self.assertEqual(control_words(0, 220, locks), (1024 | locks, 0, 0, 0))
            self.assertEqual(control_words(0, 220, locks, 2), (1024 | locks, 129, 0, 0))
            self.assertEqual(control_words(110, 220, locks, 1), (1024 | locks | 16, 0, 0, 0))
        with self.assertRaises(ValueError):
            control_words(0, 220, 17)
        with self.assertRaises(ValueError):
            control_words(0, 220, 0, 5)

    def test_no_magic_does_not_cast_with_live_target(self):
        state = SimpleNamespace(objs={1: (0, 100, 0, 200, 0), 8: (0x72880, 110, 0, 200, 0)})
        self.assertEqual(aim(state, 0, 0) & 7, 4)
        self.assertEqual(aim(state, 0, 0, use_magic=False) & 7, 3)
        for frame in range(660):
            self.assertFalse(aim(state, 0, frame, use_magic=False) & 4)

    def test_durable_no_lock_route(self):
        directory = ROOT / 'playtest-checkpoints/quartet/no-lock-progress'
        data = b''.join(path.read_bytes() for path in sorted(directory.glob('0[1-5]-*.txt')))
        rows = data.splitlines()
        self.assertEqual(len(rows), 27320)
        self.assertEqual(hashlib.sha256(data).hexdigest(), '3204353dcc4624853c6b5a19e4cbac3d5ec1be1d0d0496e16ba46384e193a8d9')
        for frame, row in enumerate(rows, 1):
            words = [int(w) for w in row.split(b',')]
            self.assertEqual(len(words), 4)
            self.assertEqual(words[0] & 6144, 0, frame)
            if frame >= 3201:
                self.assertFalse(any(w & 256 for w in words), frame)
        for filename, frame, sha in (
            ('forest-ledge-20000.state', 20000, '8a243e745483a30ae25ad6f944b808a2b259836857b97f2f506671b4fb081337'),
            ('split-ledge-20320.state', 20320, 'de5d6aa843867afb827b810d7cc8d9fd21b859aef08af38c0438b7a43fe14f90'),
            ('waterfall-split-27320.state', 27320, '0a452e09e315322b5dfaf166d006c875d2c587e93641b7b5a6663c7ae6c5e6bd'),
        ):
            state = (directory / filename).read_bytes()
            self.assertEqual(hashlib.sha256(state).hexdigest(), sha)
            self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
            self.assertEqual(int.from_bytes(state[17:21], 'little'), frame)

    def test_regroup_and_post_fin_inputs_and_checkpoints(self):
        base = ROOT / 'playtest-checkpoints/quartet'
        data = b''.join(path.read_bytes() for path in sorted((base / 'no-lock-progress').glob('0[1-3]-*.txt')))
        data += b''.join(path.read_bytes() for path in sorted((base / 'rock-regroup').glob('0[1-4]-*.txt')))
        rows = data.splitlines()
        self.assertEqual(len(rows), 21280)
        self.assertEqual(hashlib.sha256(data).hexdigest(), '87fa715ae89679e85a9293f4a2dba7eaddf0d69e6a6e8580519ae8adbe31c1d4')
        for frame, row in enumerate(rows, 1):
            words = [int(word) for word in row.split(b',')]
            self.assertEqual(len(words), 4)
            self.assertEqual(words[0] & 6144, 0, frame)
            if frame >= 3201:
                self.assertFalse(any(w & 256 for w in words), frame)
        for filename, frame, sha in (
            ('rock-experiments/dora-far-side-20320.state', 20320, 'dbe4d5365bf7df8c6c94d8a7ee78c3dc70a1bf69acf99a4b1e2ba911e7e85b7b'),
            ('rock-regroup/stern-dora-far-20640.state', 20640, 'ecc65e54c7edef993c03c7fb8b69ddaafca1312840be6be7b82b468d043e8436'),
            ('rock-regroup/three-far-20960.state', 20960, 'e6be17488764fd96898622f86d976d1318ab83dccdf4038bc2c2419bcbaea7cb'),
            ('rock-regroup/quartet-far-21280.state', 21280, '9c5208caaad2cb1113f77220a5fb5d86907a93aeff945d7a74391dd0f08a6a21'),
            ('post-fin/attract-381500.state', 381500, 'e1612aa8544443354de88a671d2e213f4c61ea60fc96f4d06a114e8bf23d9351'),
        ):
            state = (base / filename).read_bytes()
            self.assertEqual(hashlib.sha256(state).hexdigest(), sha)
            self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
            self.assertEqual(int.from_bytes(state[17:21], 'little'), frame)
        fin = (base / 'post-fin/fin-to-attract-inputs.txt').read_bytes()
        self.assertEqual(len(fin.splitlines()), 12000)
        self.assertEqual(hashlib.sha256(fin).hexdigest(), 'ddef50bbe12d261da47351d44719fcaf06417aad6901411b71b55408785bc7ec')
        for row in fin.splitlines():
            p1, p2, p3, p4 = map(int, row.split(b','))
            self.assertEqual(p1 & ~1024, 6144)
            self.assertEqual((p2, p3, p4), (0, 0, 0))

    def test_forest_next_checkpoint_and_boot_inputs(self):
        base = ROOT / 'playtest-checkpoints/quartet'
        data = b''.join(path.read_bytes() for path in sorted((base / 'no-lock-progress').glob('0[1-3]-*.txt')))
        data += b''.join(path.read_bytes() for path in sorted((base / 'rock-regroup').glob('0[1-4]-*.txt')))
        data += (base / 'forest-next/rock-to-forest-24680-inputs.txt').read_bytes()
        rows = data.splitlines()
        self.assertEqual(len(rows), 24680)
        self.assertEqual(hashlib.sha256(data).hexdigest(), '35a21783258494511392b6e9383cd8de5ebe4f5f9b262b785053090a290676b5')
        for frame, row in enumerate(rows, 1):
            words = list(map(int, row.split(b',')))
            self.assertEqual(len(words), 4)
            self.assertEqual(words[0] & 6144, 0, frame)
            if frame >= 3201:
                self.assertFalse(any(w & 256 for w in words), frame)
        state = (base / 'forest-next/forest-24680.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 24680)
        self.assertEqual(hashlib.sha256(state).hexdigest(), '911c3789a5c87eb7ba146d4b804c02c77040419ce5b001bdc5103b20c291b3ae')

    def test_staggered_forest_checkpoint_and_boot_inputs(self):
        base = ROOT / 'playtest-checkpoints/quartet'
        data = b''.join(path.read_bytes() for path in sorted((base / 'no-lock-progress').glob('0[1-3]-*.txt')))
        data += b''.join(path.read_bytes() for path in sorted((base / 'rock-regroup').glob('0[1-4]-*.txt')))
        data += (base / 'forest-next/staggered-300/inputs.txt').read_bytes()
        rows = data.splitlines()
        self.assertEqual(len(rows), 25480)
        self.assertEqual(hashlib.sha256(data).hexdigest(), '030518fdb6ca06302ad251b2d4facf806016e0eaa58129c788a92d7058b1e3f1')
        for frame, row in enumerate(rows, 1):
            words = list(map(int, row.split(b',')))
            self.assertEqual(len(words), 4)
            self.assertEqual(words[0] & 6144, 0, frame)
            if frame >= 3201:
                self.assertFalse(any(w & 256 for w in words), frame)
        state = (base / 'forest-next/staggered-300/checkpoint.state').read_bytes()
        self.assertEqual(state[:17], b'GA2-WORLD-STATE-2')
        self.assertEqual(int.from_bytes(state[17:21], 'little'), 25480)
        self.assertEqual(hashlib.sha256(state).hexdigest(), 'f479a9d45c7dd7bf43f088350269353987c9a91a802edd9de81047f5147cabb9')

    def test_ablation_artifact_hashes_and_matching_inputs(self):
        report = json.loads((ROOT / 'playtest-reports/quartet-lock-ablation.json').read_text())
        directory = ROOT / 'playtest-checkpoints/quartet/lock-ablation'
        originals = (ROOT / 'playtest-checkpoints/quartet/boot-to-settlement-inputs.txt').read_text().splitlines()[:16000]
        for result in report['results']:
            mode, locks = result['mode'], result['lock_mask']
            data = (directory / mode / 'inputs.txt').read_bytes()
            state = (directory / mode / 'end.state').read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), result['input_sha256'])
            self.assertEqual(hashlib.sha256(state).hexdigest(), result['state_sha256'])
            for frame, (actual, original) in enumerate(zip(data.decode().splitlines(), originals), 1):
                draw = frame % 4000 == 0
                self.assertEqual(tuple(map(int, actual.split(','))), rewrite_words(original, locks, draw))
            self.assertEqual(len(data.splitlines()), 16000)


if __name__ == '__main__':
    unittest.main()
