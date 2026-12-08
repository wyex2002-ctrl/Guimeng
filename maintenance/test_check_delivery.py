"""Regression coverage for the local and release delivery checks."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from check_delivery import BASE_NOTES, MANIFEST, PLAYER_NOTES, check_archives, check_checkout


class DeliveryChecks(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.version = 'v1.472'
        self.resource = b'validated resource'
        self.digest = hashlib.sha256(self.resource).hexdigest()
        self.notes = '玩家说明\n'.encode()
        self.build = dict(version=self.version, sha256=self.digest, game_res='maintenance/game.res',
                          patch_script='maintenance/patch.py', test_script='maintenance/verify.py',
                          validation_report='docs/reports/validation.json',
                          base_game_res='maintenance/base.res', sources=['maintenance/runtime.lua'])
        self.manifest = dict(current_version=self.version, latest_version=self.version,
                             latest_sha256=self.digest, game_res_sha256=self.digest,
                             latest_bytes=len(self.resource), game_res_bytes=len(self.resource),
                             package_script='maintenance/package.py', baseline_files=['input.zip'],
                             package_files=['docs/historical.md'], release_inputs=[],
                             testing_build=self.build, **self.build)
        self.report = dict(version=self.version, sha256=self.digest, bytes=len(self.resource),
                           all_passed=True)
        self.files = {name: b'fixture' for name in (
            'maintenance/input.zip', 'maintenance/runtime.lua', 'maintenance/package.py',
            self.build['patch_script'], self.build['test_script'], self.build['base_game_res'],
            'docs/historical.md')}
        self.files.update({PLAYER_NOTES: self.notes, BASE_NOTES: self.notes,
                           self.build['game_res']: self.resource})

    def snapshot(self):
        return {**self.files, MANIFEST: json.dumps(self.manifest).encode(),
                self.build['validation_report']: json.dumps(self.report).encode()}

    def write_checkout(self):
        for name, value in self.snapshot().items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(value)

    def write_release(self, *, resource=None, extra=None):
        with ZipFile(self.root / f'Guimeng_{self.version}_maintenance.zip', 'w') as archive:
            for name, value in self.snapshot().items():
                archive.writestr(name, value)
        with ZipFile(self.root / f'归梦v2.26_魔改补丁_{self.version}.zip', 'w') as archive:
            archive.writestr('Lib/game.res', self.resource if resource is None else resource)
            archive.writestr(PLAYER_NOTES, self.notes)
            if extra:
                archive.writestr(extra, b'extra')
        packages = [dict(name=path.name, bytes=path.stat().st_size,
                         sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                    for path in self.root.glob('*.zip')]
        checksums = self.root / 'checksums.json'
        checksums.write_text(json.dumps(dict(version=self.version, encryption='none',
                                             resource_sha256=self.digest, packages=packages)),
                             encoding='utf-8')
        return checksums

    def test_valid_checkout_and_release(self):
        self.write_checkout()
        self.assertEqual(check_checkout(self.root), self.version)
        self.assertEqual(check_archives(self.write_release()), self.version)

    def test_rejects_version_disagreement(self):
        self.manifest['latest_version'] = 'v1.471'
        self.write_checkout()
        with self.assertRaisesRegex(ValueError, 'version fields'):
            check_checkout(self.root)

    def test_rejects_unvalidated_or_changed_resource(self):
        self.report['all_passed'] = False
        self.write_checkout()
        with self.assertRaisesRegex(ValueError, 'did not pass'):
            check_checkout(self.root)
        self.report['all_passed'] = True
        self.files[self.build['game_res']] = b'changed resource'
        self.write_checkout()
        with self.assertRaisesRegex(ValueError, 'game.res hash'):
            check_checkout(self.root)

    def test_rejects_missing_required_checkout_input(self):
        del self.files['maintenance/input.zip']
        self.write_checkout()
        with self.assertRaisesRegex(FileNotFoundError, 'input.zip'):
            check_checkout(self.root)

    def test_rejects_player_notes_drift(self):
        self.files[BASE_NOTES] += b'edited'
        self.write_checkout()
        with self.assertRaisesRegex(ValueError, 'canonical copy'):
            check_checkout(self.root)

    def test_rejects_missing_required_kit_member(self):
        del self.files['docs/historical.md']
        with self.assertRaisesRegex(KeyError, 'docs/historical.md'):
            check_archives(self.write_release())

    def test_rejects_wrong_player_resource_even_with_valid_zip_hash(self):
        with self.assertRaisesRegex(ValueError, 'wrong game.res'):
            check_archives(self.write_release(resource=b'invalid'))

    def test_rejects_unexpected_player_member(self):
        with self.assertRaisesRegex(ValueError, 'only game.res'):
            check_archives(self.write_release(extra='change-log.txt'))

    def test_rejects_zip_changed_after_checksum(self):
        checksums = self.write_release()
        with (self.root / f'Guimeng_{self.version}_maintenance.zip').open('ab') as archive:
            archive.write(b'extra')
        with self.assertRaisesRegex(ValueError, 'ZIP hash or size'):
            check_archives(checksums)

    def test_cli_reports_expected_mismatches_without_traceback(self):
        checksums = self.write_release(resource=b'wrong resource')
        command = Path(__file__).with_name('check_delivery.py').resolve()
        result = subprocess.run([sys.executable, '-B', str(command), '--archives', str(checksums)],
                                cwd=self.root, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertEqual(result.stderr, 'Delivery check failed: Player ZIP has the wrong game.res\n')


if __name__ == '__main__':
    unittest.main()
