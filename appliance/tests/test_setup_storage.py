import importlib.util
import os
import tempfile
import unittest
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch

path = Path(__file__).resolve().parents[1] / 'setup/storage.py'
spec = importlib.util.spec_from_file_location('setup_storage', path)
storage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(storage)


class StorageSafety(unittest.TestCase):
    def test_empty_removable_drive_does_not_break_inventory(self):
        empty = {'name': '/dev/fd0', 'type': 'disk', 'size': 0}
        with patch.object(storage, 'system_devices', return_value=set()), \
             patch.object(storage, 'device_tree', return_value=[empty]), \
             patch.object(storage, 'by_id', return_value='/dev/disk/by-id/empty'), \
             patch.object(storage, 'run') as probe, \
             patch.object(storage.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout='')):
            self.assertEqual(storage.inventory()['disks'], [])
            probe.assert_not_called()

    def selection(self, **changes):
        result = {'mode': 'default', 'data_directory': 'config', 'recording_directory': 'recordings'}
        result.update(changes)
        return result

    def test_directory_escape_and_unit_injection(self):
        for value in ('/etc', '../etc', 'a/../../etc', 'a//b', '.', 'a\nb', 'a b', 'a;reboot', 'a\\b'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                storage.subdirectory(value)
        self.assertEqual(storage.subdirectory('camera-data/recordings'), 'camera-data/recordings')

    def test_overlapping_directories_are_rejected(self):
        for value in ('config', 'config/cameras'):
            with self.assertRaises(ValueError):
                storage.validate(self.selection(recording_directory=value))

    @patch.object(storage, 'inventory')
    def test_zfs_needs_explicit_blank_disks_and_confirmation(self, inventory):
        inventory.return_value = {'disks': [{'id': '/dev/disk/by-id/test-a'}, {'id': '/dev/disk/by-id/test-b'}],
                                  'filesystems': [], 'pools': [], 'zfs_available': True}
        request = self.selection(mode='zfs-create', pool='cameras', dataset='plainnvr', layout='mirror',
                                 disks=['/dev/disk/by-id/test-a', '/dev/disk/by-id/test-b'], confirmation='CREATE cameras')
        self.assertEqual(storage.validate(request)['layout'], 'mirror')
        for changes in ({'confirmation': ''}, {'disks': ['/dev/sda', '/dev/sdb']},
                        {'disks': ['/dev/disk/by-id/test-a']},
                        {'disks': ['/dev/disk/by-id/test-a'] * 2}, {'pool': 'x\nExecStart=reboot'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                storage.validate(dict(request, **changes))

    @patch.object(storage, 'inventory', return_value={'filesystems': []})
    def test_unknown_or_mounted_filesystem_is_rejected(self, inventory):
        with self.assertRaises(ValueError):
            storage.validate(self.selection(mode='filesystem', uuid='unknown'))

    @patch.object(storage, 'inventory')
    def test_exported_pool_name_is_validated_before_import(self, inventory):
        inventory.return_value = {'disks': [], 'filesystems': [], 'pools': [
            {'id': '42', 'name': 'valid_pool'}], 'zfs_available': True}
        request = self.selection(mode='zfs-import', pool_id='42', dataset='recordings',
                                 confirmation='IMPORT valid_pool')
        self.assertEqual(storage.validate(request)['pool'], 'valid_pool')
        for unsafe in ('-o', 'pool/name', 'pool\n[Service]', 'pool name'):
            with self.subTest(unsafe=unsafe), self.assertRaises(ValueError):
                inventory.return_value['pools'][0]['name'] = unsafe
                storage.validate(dict(request, confirmation=f'IMPORT {unsafe}'))

    def test_directory_handles_recheck_journal_without_requiring_empty_data(self):
        user = SimpleNamespace(pw_uid=os.geteuid(), pw_gid=os.getegid())
        with tempfile.TemporaryDirectory() as directory, patch.object(storage.pwd, 'getpwnam', return_value=user):
            root = Path(directory)
            leaf = storage.empty_directory(root, 'nested/recordings')
            self.assertEqual(leaf.stat().st_mode & 0o777, 0o700)
            (leaf / 'keep').write_text('fixture')
            self.assertEqual(storage.storage_directory(root, 'nested/recordings'), leaf)
            with self.assertRaises(ValueError):
                storage.empty_directory(root, 'nested/recordings')
            self.assertEqual((leaf / 'keep').read_text(), 'fixture')
            for name in ('../escape', '/absolute', 'missing', 'nested//child'):
                with self.assertRaises(ValueError):
                    storage.storage_directory(root, name)

    def test_invalid_leaf_never_creates_a_partial_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('new/..', 'new/.', 'new//leaf', 'new/leaf/', 'new/leaf\n',
                         'new/..\\outside', 'new/%2f', 'new/leaf\x00', 'new/âˆ•', '/absolute'):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    storage.empty_directory(root, name)
            self.assertEqual(list(root.iterdir()), [])

    def test_mount_boundary_survives_a_form_validation_regression(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'mount'
            root.mkdir()
            for escaped in ('../mount-other/data', str(root.parent / 'absolute')):
                with patch.object(storage, 'subdirectory', return_value=escaped), self.assertRaises(ValueError):
                    storage.empty_directory(root, escaped)
            self.assertEqual(list(root.parent.iterdir()), [root])

    def test_storage_mode_changes_use_the_open_directory(self):
        user = SimpleNamespace(pw_uid=os.geteuid(), pw_gid=os.getegid())
        with tempfile.TemporaryDirectory() as directory, patch.object(storage.pwd, 'getpwnam', return_value=user):
            root = Path(directory)
            selected, other = root / 'selected', root / 'other'
            selected.mkdir()
            other.mkdir()
            other.chmod(0o750)
            original = os.fchmod

            def replace_before_mode_change(fd, mode):
                selected.rename(root / 'moved')
                selected.symlink_to(other)
                original(fd, mode)

            with patch.object(storage.os, 'fchmod', side_effect=replace_before_mode_change), self.assertRaises(ValueError):
                storage.storage_directory(root, 'selected')
            self.assertEqual(other.stat().st_mode & 0o777, 0o750)
            with self.assertRaises(ValueError):
                storage.storage_directory(root, 'selected')

    def test_symlink_cannot_escape_selected_volume(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'escape').symlink_to('/etc')
            with patch.object(storage.pwd, 'getpwnam'):
                with self.assertRaises(ValueError):
                    storage.empty_directory(root, 'escape/new-directory')


if __name__ == '__main__':
    unittest.main()
