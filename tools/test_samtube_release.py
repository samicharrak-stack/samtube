import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = pathlib.Path(__file__).resolve().parent.parent

def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'tools' / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

configure = load('configure_samtube')
manifest = load('update_manifest')

class SamtubeReleaseTest(unittest.TestCase):
    def test_fork_update_feed_uses_owner_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            p = root / 'common/src/main/res/values/update_urls.xml'
            p.parent.mkdir(parents=True)
            p.write_text('<resources/>')
            configure.configure('owner/samtube', root)
            self.assertIn('https://github.com/owner/samtube/releases/latest/download/samtube.json', p.read_text())
            self.assertNotIn('yashoncode', p.read_text())

    def test_invalid_repository_is_rejected_before_writes(self):
        with self.assertRaises(ValueError):
            configure.configure('../repo<script>')

    def test_manifest_downloads_actual_fork_apks_without_external_translation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'mobile').mkdir()
            (root / 'CHANGELOG.md').write_text('## 3.9.0 Merry Christmax\n- **Gold edition.** Test\n')
            (root / 'mobile/build.gradle').write_text('versionCode 30900\nversionName "3.9.0 Merry Christmax"\n')
            (root / 'samtube_3.9.0_universal.apk').write_bytes(b'test-fixture-only')
            (root / 'samtube_3.9.0_arm64-v8a.apk').write_bytes(b'arm-fixture')
            out = root / 'samtube.json'
            argv = ['update_manifest.py', '--repo', 'owner/samtube', '--tag', 'v3.9.0', '--dist', str(root), '--out', str(out)]
            with patch.object(manifest, 'ROOT', root), patch.object(manifest, 'app_languages', return_value={'ar': 'ar'}), patch.object(manifest, 'translate', side_effect=AssertionError('No external requests permitted')), patch.object(sys, 'argv', argv):
                manifest.main()
            result = json.loads(out.read_text())
            self.assertEqual(result['3.9.0']['versionCode'], 30900)
            self.assertEqual(result['package']['downloadSize'], 17)
            self.assertEqual(result['package']['downloadUrlList'], ['https://github.com/owner/samtube/releases/download/v3.9.0/samtube_3.9.0_universal.apk'])
            self.assertEqual(result['package']['downloadSize_arm64-v8a'], 11)

    def test_missing_universal_apk_stops_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / 'mobile').mkdir()
            (root / 'CHANGELOG.md').write_text('## 3.9.0 Name\n- Test\n')
            (root / 'mobile/build.gradle').write_text('versionCode 30900\nversionName "3.9.0 Name"\n')
            argv = ['tool', '--repo', 'owner/samtube', '--tag', 'v3.9.0', '--dist', tmp, '--out', str(root / 'out.json')]
            with patch.object(manifest, 'ROOT', root), patch.object(manifest, 'app_languages', return_value={}), patch.object(sys, 'argv', argv), self.assertRaises(SystemExit):
                manifest.main()

if __name__ == '__main__':
    unittest.main()
