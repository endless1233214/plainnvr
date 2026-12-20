"""Real tiny dpkg archives exercise the offline gate without an OS build."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'installer/security-packages.sh'


@unittest.skipUnless(shutil.which('dpkg-deb') and shutil.which('sh'), 'Requires Debian package tools')
class OfflineSecurityPackages(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='plainnvr-package-fixture-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.binary = self.root / 'binary'
        self.pool = self.binary / 'pool/main/p/plainnvr'
        self.udeb_pool = self.binary / 'pool-udeb/main/p/plainnvr'
        self.pool.mkdir(parents=True)
        self.udeb_pool.mkdir(parents=True)
        self.serial = 0
        self.deb = self.package('pnvr-fixture', destination=self.pool)
        self.common = self.package('pnvr-common', architecture='all', destination=self.pool)
        self.udeb = self.package('pnvr-fixture-udeb', form='udeb', destination=self.udeb_pool)
        self.lock = self.root / 'security.lock'
        self.lock.write_text('\n'.join(
            f'{name} 1:1.0-1 {form} {hashlib.sha256(path.read_bytes()).hexdigest()}'
            for name, form, path in [('pnvr-fixture', 'deb', self.deb),
                                     ('pnvr-common', 'deb', self.common),
                                     ('pnvr-fixture-udeb', 'udeb', self.udeb)]) + '\n')

    def package(self, name, version='1:1.0-1', architecture='amd64', form='deb', destination=None, payload='fixture'):
        self.serial += 1
        source = self.root / f'source-{self.serial}'
        control = source / 'DEBIAN'
        control.mkdir(parents=True)
        (control / 'control').write_text(
            f'Package: {name}\nVersion: {version}\nArchitecture: {architecture}\n'
            'Maintainer: Synthetic Fixture <fixture@example.invalid>\n'
            f'Section: {"debian-installer" if form == "udeb" else "misc"}\n'
            'Description: Disposable PlainNVR qualification package\n')
        (source / 'fixture.txt').write_text(payload)
        target = (destination or self.root) / f'{name}_{version.split(":", 1)[-1]}_{architecture}.{form}'
        subprocess.run(['dpkg-deb', '--build', '--root-owner-group', str(source), str(target)],
                       check=True, capture_output=True, text=True)
        return target

    def verify(self, success):
        result = subprocess.run(['sh', str(SCRIPT), str(self.lock), 'offline', str(self.binary)],
                                capture_output=True, text=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('pnvr-common\t1:1.0-1\tall\tdeb', result.stdout)
            self.assertIn('pnvr-fixture-udeb\t1:1.0-1\tamd64\tudeb', result.stdout)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout)
        return result

    def test_valid_amd64_all_and_udeb_with_epoch(self):
        self.verify(True)

    def test_old_extra_package_is_rejected_and_not_deleted(self):
        old = self.package('pnvr-fixture', version='1:0.9-1', destination=self.pool)
        self.verify(False)
        self.assertTrue(old.is_file())
        self.assertTrue(self.deb.is_file())

    def test_duplicate_in_another_pool_subdirectory_is_rejected(self):
        extra = self.binary / 'pool/extra'
        extra.mkdir()
        shutil.copyfile(self.deb, extra / self.deb.name)
        self.assertIn('duplicate', self.verify(False).stderr)

    def test_renamed_duplicate_cannot_evade_metadata_scan(self):
        shutil.copyfile(self.deb, self.pool / 'innocent-name.deb')
        self.verify(False)

    def test_missing_package_is_rejected(self):
        self.udeb.unlink()
        self.assertIn('found 0', self.verify(False).stderr)

    def test_changed_payload_with_valid_metadata_is_rejected(self):
        self.package('pnvr-fixture', destination=self.pool, payload='different bytes')
        self.assertIn('SHA-256 mismatch', self.verify(False).stderr)

    def test_wrong_architecture_is_rejected(self):
        wrong = self.package('pnvr-fixture', architecture='arm64')
        shutil.copyfile(wrong, self.deb)
        self.assertIn('Unexpected pinned package identity', self.verify(False).stderr)

    def test_wrong_metadata_package_name_is_rejected(self):
        wrong = self.package('pnvr-other')
        shutil.copyfile(wrong, self.deb)
        self.assertIn('found 0', self.verify(False).stderr)

    def test_udeb_in_deb_pool_is_rejected(self):
        shutil.move(self.udeb, self.pool / self.udeb.name)
        self.assertIn('wrong pool or format', self.verify(False).stderr)

    def test_duplicate_lock_entry_is_rejected(self):
        self.lock.write_text(self.lock.read_text() + self.lock.read_text().splitlines()[0] + '\n')
        self.assertIn('Invalid or duplicate security pin', self.verify(False).stderr)


@unittest.skipUnless(shutil.which('sh'), 'Requires shell')
class InstallerLzmaPin(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='plainnvr-initrd-lzma-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        lock = SCRIPT.with_suffix('.lock')
        self.row = next(line for line in lock.read_text().splitlines()
                        if line.startswith('liblzma5-udeb '))
        self.version = self.row.split()[1]
        self.lock = self.root / 'lock'
        self.lock.write_text(self.row + '\n')
        self.status = self.root / 'status'

    def verify_profiles(self, content, success):
        self.status.write_text(content)
        for profile in ('text', 'gtk'):
            with self.subTest(profile=profile):
                result = subprocess.run(['sh', str(SCRIPT), str(self.lock),
                                         'initrd-status', str(self.status), profile],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)

    def test_exact_lzma_pin_is_required_in_both_profiles(self):
        self.verify_profiles(f'Package: liblzma5-udeb\nVersion: {self.version}\n\n', True)

    def test_missing_lzma_is_rejected_in_both_profiles(self):
        self.verify_profiles('Package: unrelated\nVersion: 1\n\n', False)

    def test_old_lzma_is_rejected_in_both_profiles(self):
        self.verify_profiles('Package: liblzma5-udeb\nVersion: 5.8.1-1+deb13u2\n\n', False)


@unittest.skipUnless(shutil.which('sh'), 'Requires shell')
class BusyBoxInitrdStatusTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='plainnvr-initrd-busybox-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.version = '1:1.37.0-6+plainnvr1'
        self.lock = self.root / 'lock'
        self.lock.write_text(f'busybox-udeb {self.version} udeb ' + '0' * 64 + '\n')
        self.status = self.root / 'status'

    def verify_profiles(self, content, success):
        self.status.write_text(content)
        for profile in ('text', 'gtk'):
            with self.subTest(profile=profile):
                result = subprocess.run(['sh', str(SCRIPT), str(self.lock),
                                         'initrd-status', str(self.status), profile],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)

    def test_exact_busybox_pin_is_required_in_both_profiles(self):
        self.verify_profiles(f'Package: busybox-udeb\nVersion: {self.version}\n\n', True)

    def test_missing_busybox_is_rejected_in_both_profiles(self):
        self.verify_profiles('Package: unrelated\nVersion: 1\n\n', False)

    def test_old_busybox_is_rejected_in_both_profiles(self):
        self.verify_profiles('Package: busybox-udeb\nVersion: 1:1.37.0-6+b9\n\n', False)


@unittest.skipUnless(shutil.which('sh'), 'Requires shell')
class OptionalIscsiInitrdStatusTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='plainnvr-initrd-iscsi-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.lock = self.root / 'lock'
        self.status = self.root / 'status'
        self.version = '2.1.11-1+deb13u2+plainnvr1'
        self.lock.write_text(f'open-iscsi-udeb {self.version} udeb ' + '0' * 64 + '\n')

    verify_profiles = BusyBoxInitrdStatusTests.verify_profiles

    def test_present_iscsi_matches_pin_in_both_profiles(self):
        self.verify_profiles(f'Package: open-iscsi-udeb\nVersion: {self.version}\n\n', True)

    def test_absent_iscsi_is_optional_in_both_profiles(self):
        # The offline pool must contain the pin; initrds may omit network storage.
        self.verify_profiles('Package: unrelated\nVersion: 1\n\n', True)

    def test_old_iscsi_is_rejected_in_both_profiles(self):
        self.verify_profiles('Package: open-iscsi-udeb\nVersion: 2.1.11-1+deb13u2\n\n', False)


if __name__ == '__main__':
    unittest.main()
