"""Browser replay catalog must match the native checkpoint timeline."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile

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

    def test_web_render_hashes_come_from_archived_reference_experiments(self):
        cases = json.loads((ROOT / 'tests/web_render_reference.json').read_text())
        self.assertEqual([(c['flip'], c['blank']) for c in cases],
                         [(0, False), (1, False), (2, False), (3, False), (0, True)])
        archive_root = ROOT / 'playtest-checkpoints/reference/mame2003-plus'
        header = b'P6\n320 224\n255\n'
        for case in cases:
            with zipfile.ZipFile(archive_root / case['archive']) as archive:
                image = archive.read(case['member'])
            self.assertTrue(image.startswith(header))
            rgb = image[len(header):]
            self.assertEqual(len(rgb), 320 * 224 * 3)
            rgba = bytearray(320 * 224 * 4)
            rgba[0::4], rgba[1::4], rgba[2::4] = rgb[0::3], rgb[1::3], rgb[2::3]
            rgba[3::4] = b'\xff' * (320 * 224)
            self.assertEqual(hashlib.sha256(rgba).hexdigest(), case['rgba_sha256'], case['name'])

    @unittest.skipUnless(shutil.which('node'), 'Node is required for browser control tests')
    def test_browser_controls_and_session_races(self):
        subprocess.run(['node', 'tools/test_web_controls.cjs'], cwd=ROOT, check=True,
                       capture_output=True, text=True)

    def test_rom_manifest_has_expected_regions(self):
        manifest = json.loads((ROOT / 'tools/ga2_manifest.json').read_text())
        self.assertEqual(manifest['revision'], 'World, Rev B')
        self.assertEqual(manifest['regions']['v60'], 0x200000)
        self.assertEqual(manifest['regions']['tiles'], 0x400000)
        self.assertEqual(manifest['regions']['sprites'], 0x1000000)

if __name__ == '__main__': unittest.main()
