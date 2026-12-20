"""Offline policy transactions; no sysctl, service or crash operations."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'debian/prepare-coredump.py'
SPEC = importlib.util.spec_from_file_location('coredump_policy', SCRIPT)
policy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(policy)
TEMPLATES = SCRIPT.parents[1] / 'coredump'


@unittest.skipUnless(shutil.which('dpkg-divert') and hasattr(os, 'geteuid') and os.geteuid() == 0,
                     'Requires Debian tools and root in disposable staging')
class CoredumpPolicy(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='plainnvr-core-policy-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        admin = self.root / 'var/lib/dpkg'
        admin.mkdir(parents=True)
        (admin / 'status').write_text(''.join(
            f'Package: {name}\nStatus: install ok installed\nArchitecture: amd64\n'
            f'Version: {policy.PACKAGE_VERSION}\nMaintainer: Fixture <fixture@example.invalid>\n'
            'Description: disposable fixture\n\n'
            for name in ['systemd', 'libsystemd-shared']))
        self.vendor = {policy.SYSCTL: b'kernel.core_pattern=|/usr/lib/systemd/systemd-coredump\nfs.suid_dumpable=2\n'}

    def prepare(self, check=False):
        return policy.prepare(self.root, TEMPLATES, self.vendor, check)

    def write(self, relative, text):
        p = self.root / relative
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    def no_diversion(self):
        self.assertFalse((self.root / 'var/lib/dpkg/diversions').exists())

    def test_idempotent_preparation_precedes_package_and_preserves_zero(self):
        first = self.prepare()
        self.assertEqual(first, self.prepare())
        self.assertEqual(first, self.prepare(check=True))
        managed = (self.root / policy.SYSCTL).read_text()
        self.assertIn('fs.suid_dumpable=0\n', managed)
        self.assertNotIn('fs.suid_dumpable=2', managed)
        self.assertEqual(subprocess.check_output(
            ['dpkg-divert', f'--root={self.root}', '--truename', '/' + policy.SYSCTL],
            text=True).strip(), '/' + policy.SYSCTL + '.distrib')
        limits = (self.root / 'usr/lib/systemd/system.conf.d/30-plainnvr-coredump.conf').read_text()
        self.assertIn('DefaultLimitCORE=64M:infinity', limits)

    def test_existing_vendor_file_is_preserved_by_real_diversion(self):
        self.write(policy.SYSCTL, self.vendor[policy.SYSCTL].decode())
        self.prepare()
        self.assertEqual((self.root / (policy.SYSCTL + '.distrib')).read_bytes(), self.vendor[policy.SYSCTL])
        self.prepare(check=True)

    def test_owner_sysctl_conflict_fails_before_mutation(self):
        self.write('etc/sysctl.d/90-owner.conf', 'kernel.core_pattern=/owner/core\n')
        with self.assertRaisesRegex(ValueError, 'Owner core policy'):
            self.prepare()
        self.no_diversion()
        self.assertFalse((self.root / policy.SYSCTL).exists())

    def test_owner_hard_core_limit_is_not_replaced(self):
        self.write('etc/systemd/system.conf.d/90-owner.conf', '[Manager]\nDefaultLimitCORE=8M:16M\n')
        with self.assertRaisesRegex(ValueError, 'Owner core policy'):
            self.prepare()
        self.no_diversion()

    def test_only_exact_debian_default_core_limit_is_allowed(self):
        p = self.write('usr/lib/systemd/system.conf.d/10-coredump-debian.conf',
                       '[Manager]\nDefaultLimitCORE=0:infinity\n')
        self.prepare()
        p.write_text('[Manager]\nDefaultLimitCORE=0:8M\n')
        before = (self.root / policy.SYSCTL).read_bytes()
        with self.assertRaisesRegex(ValueError, 'Owner core policy'):
            self.prepare()
        self.assertEqual(before, (self.root / policy.SYSCTL).read_bytes())

    def test_ignore_failure_sysctl_override_is_still_a_conflict(self):
        self.write('etc/sysctl.d/90-owner.conf', '-kernel/core_pattern=/owner/core\n')
        with self.assertRaisesRegex(ValueError, 'Owner core policy'):
            self.prepare()
        self.no_diversion()

    def test_owner_pam_limit_is_not_replaced(self):
        self.write('etc/security/limits.d/owner.conf', '* hard core 16384\n')
        with self.assertRaisesRegex(ValueError, 'Owner PAM'):
            self.prepare()
        self.no_diversion()

    def test_external_config_symlink_is_not_followed(self):
        target = self.root / 'etc/sysctl.d/90-owner.conf'
        target.parent.mkdir(parents=True)
        target.symlink_to('/etc/passwd')
        with self.assertRaisesRegex(ValueError, 'escapes staging'):
            self.prepare()
        self.no_diversion()

    def test_existing_alternate_diversion_is_preserved(self):
        subprocess.run(['dpkg-divert', f'--root={self.root}', '--package', 'owner-package',
                        '--divert', '/' + policy.SYSCTL + '.owner', '--add', '/' + policy.SYSCTL],
                       check=True, capture_output=True)
        before = (self.root / 'var/lib/dpkg/diversions').read_bytes()
        with self.assertRaisesRegex(ValueError, 'another policy'):
            self.prepare()
        self.assertEqual(before, (self.root / 'var/lib/dpkg/diversions').read_bytes())

    def test_changed_vendor_file_requires_new_review(self):
        self.prepare()
        self.write(policy.SYSCTL + '.distrib', 'changed vendor version\n')
        with self.assertRaisesRegex(ValueError, 'vendor sysctl changed'):
            self.prepare()

    def test_modified_policy_fails_closed(self):
        self.prepare()
        self.write(policy.SYSCTL, 'fs.suid_dumpable=2\n')
        with self.assertRaisesRegex(ValueError, 'differs'):
            self.prepare(check=True)

    def test_check_requires_preserved_vendor_file(self):
        self.prepare()
        (self.root / (policy.SYSCTL + '.distrib')).unlink()
        with self.assertRaisesRegex(ValueError, 'Preserved vendor policy missing'):
            self.prepare(check=True)

    def test_changed_metadata_permissions_fail_before_repair(self):
        self.prepare()
        p = self.root / policy.POLICY
        p.chmod(0o666)
        with self.assertRaisesRegex(ValueError, 'policy record changed'):
            self.prepare()
        self.assertEqual(p.stat().st_mode & 0o777, 0o666)

    def test_check_requires_root_group_for_managed_files(self):
        self.prepare()
        p = self.root / policy.SYSCTL
        os.chown(p, 0, 12345)
        with self.assertRaisesRegex(ValueError, 'Managed policy missing'):
            self.prepare(check=True)

    def test_root_host_and_unreviewed_package_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'prohibited'):
            policy.offline_root('/')
        deb = self.write('invalid.deb', 'unreviewed package')
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            policy.vendor_files(deb)


if __name__ == '__main__':
    unittest.main()
