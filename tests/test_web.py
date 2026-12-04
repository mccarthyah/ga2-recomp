"""Browser replay catalog must match the native checkpoint timeline."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('build_web', ROOT / 'tools/build_web.py')
web = importlib.util.module_from_spec(spec)
spec.loader.exec_module(web)


class BrowserCatalogTests(unittest.TestCase):
    def test_catalog_has_all_rosters_and_long_routes(self):
        with tempfile.TemporaryDirectory() as path:
            out = Path(path)
            rows = web.catalog(out / 'replays')
            self.assertEqual(len(rows), 19)
            self.assertEqual(len({r['id'] for r in rows}), len(rows))
            self.assertEqual({r['id'] for r in rows[:15]}, {d for d, _ in web.ROWS})
            for r in rows:
                state = out / r['state']
                stream = out / r['inputs']
                self.assertTrue(state.is_file(), r['id'])
                self.assertEqual(web.frame(state), r['startFrame'])
                with stream.open() as lines:
                    self.assertEqual(sum(1 for _ in lines), r['endFrame'] - r['startFrame'])
                self.assertEqual(len(r['endSha256']), 64)
            self.assertTrue(all(not p.name.endswith('.zip') for p in out.rglob('*')))

    def test_frame_rejects_incompatible_state(self):
        with tempfile.TemporaryDirectory() as path:
            bad = Path(path) / 'bad.state'
            bad.write_bytes(b'wrong')
            with self.assertRaises(ValueError): web.frame(bad)

    def test_rom_manifest_has_expected_regions(self):
        manifest = json.loads((ROOT / 'tools/ga2_manifest.json').read_text())
        self.assertEqual(manifest['revision'], 'World, Rev B')
        self.assertEqual(manifest['regions']['v60'], 0x200000)
        self.assertEqual(manifest['regions']['tiles'], 0x400000)
        self.assertEqual(manifest['regions']['sprites'], 0x1000000)

if __name__ == '__main__': unittest.main()
