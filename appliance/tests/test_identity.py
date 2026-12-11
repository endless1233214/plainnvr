"""Disposable account, rollback and CIFS fixtures for incoming RAUC roots."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'update'))
import identity


@unittest.skipUnless(getattr(os, 'geteuid', lambda: -1)() == 0,
                     'numeric ownership fixtures require root')
class IncomingIdentity(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        base = Path(self.temporary.name)
        self.old, self.new, self.data = (base / name for name in ('old', 'new', 'data'))
        for root in (self.old, self.new):
            (root / 'etc/systemd/system').mkdir(parents=True)
        self.data.mkdir()
        os.chown(self.data, 986, 988)
        self.old_passwd = 'root:x:0:0::/root:/bin/sh\nplainnvr:x:986:988::/var/lib/plainnvr:/usr/sbin/nologin\n'
        self.old_group = 'root:x:0:\nplainnvr:x:988:\n'
        (self.old / 'etc/passwd').write_text(self.old_passwd)
        (self.old / 'etc/group').write_text(self.old_group)
        (self.new / 'etc/passwd').write_text(
            'root:x:0:0::/root:/bin/sh\n'
            'polkitd:x:986:986::/:/usr/sbin/nologin\n'
            'systemd-resolve:x:988:988::/:/usr/sbin/nologin\n'
            'plainnvr:x:50000:50000::/var/lib/plainnvr:/usr/sbin/nologin\n')
        (self.new / 'etc/group').write_text(
            'root:x:0:\npolkitd:x:986:\nsystemd-resolve:x:988:\n'
            'plainnvr:x:50000:\n')
        (self.new / 'usr/lib/polkit-1').mkdir(parents=True)
        self.polkit = self.new / 'usr/lib/polkit-1/state'
        self.polkit.write_text('package-owned polkit fixture')
        os.chown(self.polkit, 986, 986)
        (self.new / 'usr/lib/systemd').mkdir(parents=True)
        self.resolved = self.new / 'usr/lib/systemd/resolved-state'
        self.resolved.write_text('package-owned resolved fixture')
        os.chown(self.resolved, 988, 988)
        (self.new / 'var/lib/plainnvr').mkdir(parents=True)
        self.plainnvr = self.new / 'var/lib/plainnvr/new-slot-state'
        self.plainnvr.write_text('incoming-root file')
        os.chown(self.plainnvr, 50000, 50000)
        self.cifs = (self.old / 'etc/systemd/system/srv-plainnvr-storage.mount')
        self.cifs.write_text('[Mount]\nType=cifs\nOptions=uid=986,gid=988,forceuid,forcegid,file_mode=0600,dir_mode=0700\n')
        (self.new / 'etc/systemd/system/srv-plainnvr-storage.mount').write_bytes(self.cifs.read_bytes())

    def assert_reconciled(self):
        self.assertEqual(identity._number(identity._entries(self.new / 'etc/passwd'), 'plainnvr', 2), 986)
        self.assertEqual(identity._number(identity._entries(self.new / 'etc/passwd'), 'plainnvr', 3), 988)
        self.assertEqual(identity._number(identity._entries(self.new / 'etc/group'), 'plainnvr', 2), 988)
        self.assertEqual(identity._number(identity._entries(self.new / 'etc/passwd'), 'polkitd', 2), 60000)
        self.assertEqual(identity._number(identity._entries(self.new / 'etc/group'), 'systemd-resolve', 2), 60000)
        self.assertEqual(identity._number(identity._entries(self.new / 'etc/passwd'), 'systemd-resolve', 3), 60000)
        self.assertEqual((self.polkit.stat().st_uid, self.polkit.stat().st_gid), (60000, 986))
        self.assertEqual((self.resolved.stat().st_uid, self.resolved.stat().st_gid), (988, 60000))
        self.assertEqual((self.plainnvr.stat().st_uid, self.plainnvr.stat().st_gid), (986, 988))
        self.assertEqual((self.data.stat().st_uid, self.data.stat().st_gid), (986, 988))
        self.assertEqual((self.old / 'etc/passwd').read_text(), self.old_passwd)
        self.assertEqual((self.old / 'etc/group').read_text(), self.old_group)
        self.assertEqual(self.cifs.read_bytes(),
                         (self.new / 'etc/systemd/system/srv-plainnvr-storage.mount').read_bytes())
        self.assertFalse((self.new / identity.PLAN).exists())

    def test_collision_and_repeat_are_safe_for_both_slots(self):
        result = identity.reconcile(self.new, self.old, self.data)
        self.assertEqual(result['uid_collision'], 'polkitd')
        self.assertEqual(result['gid_collision'], 'systemd-resolve')
        self.assert_reconciled()
        identity.reconcile(self.new, self.old, self.data)
        self.assert_reconciled()

    def test_interruption_during_package_file_relocation_resumes(self):
        original = identity.os.lchown
        count = 0

        def interrupted(*args):
            nonlocal count
            original(*args)
            count += 1
            if count == 1:
                raise KeyboardInterrupt('simulated power interruption')

        with patch.object(identity.os, 'lchown', side_effect=interrupted):
            with self.assertRaises(KeyboardInterrupt):
                identity.reconcile(self.new, self.old, self.data)
        self.assertTrue((self.new / identity.PLAN).exists())
        self.assertEqual((self.data.stat().st_uid, self.data.stat().st_gid), (986, 988))
        identity.reconcile(self.new, self.old, self.data)
        self.assert_reconciled()

    def test_interruption_between_group_and_primary_gid_updates_resumes(self):
        original = identity._write_field

        def interrupted(path, name, field, expected, replacement):
            original(path, name, field, expected, replacement)
            if path == self.new / 'etc/group' and name == 'systemd-resolve':
                raise KeyboardInterrupt('simulated power interruption')

        with patch.object(identity, '_write_field', side_effect=interrupted):
            with self.assertRaises(KeyboardInterrupt):
                identity.reconcile(self.new, self.old, self.data)
        identity.reconcile(self.new, self.old, self.data)
        self.assert_reconciled()

    def test_cifs_or_data_owner_mismatch_fails_before_mutation(self):
        original = (self.new / 'etc/passwd').read_bytes()
        (self.new / 'etc/systemd/system/srv-plainnvr-storage.mount').write_text(
            '[Mount]\nType=cifs\nOptions=uid=42,gid=43,forceuid,forcegid\n')
        with self.assertRaisesRegex(RuntimeError, 'CIFS'):
            identity.reconcile(self.new, self.old, self.data)
        self.assertEqual((self.new / 'etc/passwd').read_bytes(), original)
        self.assertFalse((self.new / identity.PLAN).exists())
        (self.new / 'etc/systemd/system/srv-plainnvr-storage.mount').write_bytes(self.cifs.read_bytes())
        os.chown(self.data, 42, 43)
        with self.assertRaisesRegex(RuntimeError, 'Persistent data owner'):
            identity.reconcile(self.new, self.old, self.data)
        self.assertEqual((self.new / 'etc/passwd').read_bytes(), original)

    def test_other_installed_identity_is_not_assumed_to_be_986(self):
        (self.old / 'etc/passwd').write_text(self.old_passwd.replace('986:988', '777:778'))
        (self.old / 'etc/group').write_text(self.old_group.replace('988', '778'))
        os.chown(self.data, 777, 778)
        self.cifs.write_text(self.cifs.read_text().replace('986', '777').replace('988', '778'))
        (self.new / 'etc/systemd/system/srv-plainnvr-storage.mount').write_bytes(self.cifs.read_bytes())
        identity.reconcile(self.new, self.old, self.data)
        self.assertEqual(identity._number(identity._entries(self.new / 'etc/passwd'), 'plainnvr', 2), 777)
        self.assertEqual(identity._number(identity._entries(self.new / 'etc/group'), 'plainnvr', 2), 778)
        self.assertEqual((self.data.stat().st_uid, self.data.stat().st_gid), (777, 778))

    def test_ambiguous_collision_and_privileged_package_file_fail_closed(self):
        passwd = self.new / 'etc/passwd'
        original = passwd.read_text()
        passwd.write_text(original + 'duplicate:x:986:986::/:/usr/sbin/nologin\n')
        with self.assertRaisesRegex(RuntimeError, 'Ambiguous'):
            identity.reconcile(self.new, self.old, self.data)
        self.assertFalse((self.new / identity.PLAN).exists())
        passwd.write_text(original)
        self.polkit.chmod(0o4755)
        with self.assertRaisesRegex(RuntimeError, 'Privileged package-owned'):
            identity.reconcile(self.new, self.old, self.data)
        self.assertEqual((self.data.stat().st_uid, self.data.stat().st_gid), (986, 988))
        self.assertTrue((self.new / identity.PLAN).exists())

    def test_factory_identity_collision_fails_before_mutation(self):
        passwd = self.new / 'etc/passwd'
        original = passwd.read_text()
        passwd.write_text(original + 'other:x:50000:50000::/:/usr/sbin/nologin\n')
        with self.assertRaisesRegex(RuntimeError, 'shared'):
            identity.reconcile(self.new, self.old, self.data)
        self.assertFalse((self.new / identity.PLAN).exists())
        self.assertEqual((self.polkit.stat().st_uid, self.polkit.stat().st_gid), (986, 986))
