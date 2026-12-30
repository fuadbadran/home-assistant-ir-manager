"""Regression checks for the HACS remediation, with a temporary installation."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / 'custom_components' / 'daikin_ir_manager'


class HacsReview(unittest.TestCase):
    def test_no_bundled_guard_or_generated_on_timer(self):
        for name in ('definition_guard.py', 'entrance_hall_ir_th.yaml'):
            self.assertFalse((COMPONENT / name).exists())
        self.assertNotIn('register_guard', (COMPONENT / '__init__.py').read_text())
        self.assertNotIn('build_on_timer', (COMPONENT / 'climate.py').read_text())
        self.assertNotIn('def build_on_timer', (COMPONENT / 'daikin64_timer.py').read_text())

    def test_versioned_owned_resource_in_documentation(self):
        version = json.loads((COMPONENT / 'manifest.json').read_text())['version']
        self.assertIn(f"VERSION = '{version}'", (COMPONENT / 'const.py').read_text())
        self.assertIn(
            f'/daikin_ir_manager/remote-card.js?v={version}', (ROOT / 'SETUP.md').read_text()
        )
        self.assertIn('2026.12.0', (ROOT / 'README.md').read_text())

    def test_backup_and_retire_only_own_obsolete_files(self):
        spec = spec_from_file_location('install', ROOT / 'tools' / 'install.py')
        install = module_from_spec(spec)
        spec.loader.exec_module(install)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'configuration.yaml').write_text('# untouched')
            target = root / 'custom_components' / 'daikin_ir_manager'
            target.mkdir(parents=True)
            retired = ('definition_guard.py', 'entrance_hall_ir_th.yaml')
            for name in retired:
                (target / name).write_text('old bundled code')
            (target / 'custom.txt').write_text('keep my file')
            upstream = root / 'custom_components' / 'tuya_local' / 'devices'
            upstream.mkdir(parents=True)
            (upstream / retired[1]).write_text('user Tuya definition')
            www = root / 'www' / 'home-assistant-ir-manager'
            www.mkdir(parents=True)
            (www / 'remote-card.js').write_text('old user asset')
            with redirect_stdout(io.StringIO()):
                install.install(root, backup=True)
            backup = next((root / 'backups').iterdir())
            for name in retired:
                self.assertFalse((target / name).exists())
                self.assertEqual((backup / name).read_text(), 'old bundled code')
            self.assertEqual((target / 'custom.txt').read_text(), 'keep my file')
            self.assertEqual((upstream / retired[1]).read_text(), 'user Tuya definition')
            self.assertEqual((www / 'remote-card.js').read_text(), 'old user asset')
            self.assertEqual((root / 'configuration.yaml').read_text(), '# untouched')
