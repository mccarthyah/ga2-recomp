"""Validate recorded repros without requiring a compiled native or WASM runtime."""
import json
import unittest

from tools.check_gameplay_regressions import MANIFEST, verify_inputs


class GameplayRegressionFixtureTests(unittest.TestCase):
    def test_recorded_inputs_and_starting_checkpoints(self):
        manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
        self.assertEqual(manifest['frames'], 4000)
        self.assertEqual(len(manifest['cases']), 3)
        streams = verify_inputs(manifest)
        for case in manifest['cases']:
            self.assertEqual(len(streams[case['name']].splitlines()), manifest['frames'])
            self.assertTrue(case['dispatches'])
            self.assertEqual(len(case['end_sha256']), 64)


if __name__ == '__main__':
    unittest.main()
