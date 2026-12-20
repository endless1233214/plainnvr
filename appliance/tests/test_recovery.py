import contextlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'support'))
import diagnostics
import recovery


class RecoverySafety(unittest.TestCase):
    def test_boot_repair_missing_vendor_chain_prevents_writes(self):
        with patch.object(recovery.os, 'geteuid', return_value=0), \
             patch.object(recovery.Path, 'read_text', return_value='boot=live'), \
             patch.object(recovery, 'boot_plan', return_value={}), \
             patch.object(recovery, 'vendor_efi_images', side_effect=RuntimeError('Missing signed image')), \
             patch.object(recovery, 'run') as command, \
             patch.object(recovery, 'mounted') as mount:
            with self.assertRaisesRegex(ValueError, 'Missing signed image'):
                recovery.repair_bootloader({})
            command.assert_not_called()
            mount.assert_not_called()

    def boot_repair_fixture(self, fail=False):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            plan = {'slots': {'A': 'a', 'B': 'b'}, 'esp': '/dev/fixture2',
                    'disk': '/dev/fixture', 'esp_uuid': 'AAAA-BBBB',
                    'esp_uuids': ['AAAA-BBBB'], 'grub_cfg': b'existing A/B menu'}
            calls = []
            def command(*args, **kwargs):
                calls.append(args)
                if args[0] == 'mount':
                    esp = Path(args[-1])
                    (esp / 'grub').mkdir()
                    (esp / 'grub/grub.cfg').write_bytes(plan['grub_cfg'])
                if args[0] == 'blkid': return plan['esp_uuid']
                return ''
            def install(esp, images, register=False, *, run):
                self.assertEqual(images, {'vendor': 'verified'})
                self.assertEqual((Path(esp) / 'grub/grub.cfg').read_bytes(), plan['grub_cfg'])
                if fail: raise fail if isinstance(fail, Exception) else RuntimeError('image mismatch')
            with patch.object(recovery.os, 'geteuid', return_value=0), \
                 patch.object(recovery.Path, 'read_text', return_value='boot=live'), \
                 patch.object(recovery, 'boot_plan', return_value=plan), \
                 patch.object(recovery, 'vendor_efi_images', return_value={'vendor': 'verified'}), \
                 patch.object(recovery, 'mounted', side_effect=lambda *a, **kw: contextlib.nullcontext(root)), \
                 patch.object(recovery, 'device', side_effect=lambda ref: ref), \
                 patch.object(recovery, 'verify_root'), patch.object(recovery, 'directory'), \
                 patch.object(recovery, 'run', side_effect=command), \
                 patch.object(recovery._vendor_efi, 'install_vendor_efi', side_effect=install) as installer, \
                 patch.object(recovery, 'write_support') as write, patch.object(recovery.os, 'sync'):
                if fail:
                    with self.assertRaisesRegex(ValueError, 'Do not reboot'):
                        recovery.repair_bootloader({})
                    write.assert_not_called()
                else:
                    recovery.repair_bootloader({})
                    self.assertEqual(write.call_count, 2)
                installer.assert_called_once()
                self.assertEqual(calls[-1][0], 'umount')
                self.assertFalse(any('--force' in args for args in calls))

    def test_boot_repair_reuses_vendor_verification_and_preserves_menu(self):
        self.boot_repair_fixture()

    def test_boot_repair_verification_failure_unmounts_without_root_changes(self):
        self.boot_repair_fixture(fail=True)

    def test_boot_repair_command_failure_requires_recovery_and_unmounts(self):
        for error in (ValueError('copy failed'), OSError('ESP read failed'),
                      recovery.subprocess.TimeoutExpired('grub-install', 180)):
            with self.subTest(error=type(error).__name__):
                self.boot_repair_fixture(fail=error)

    def test_failed_repair_disables_reboot_after_prior_success(self):
        for failed_action in (2, 4):
            with self.subTest(failed_action=failed_action):
                gtk = MagicMock()
                gtk.ResponseType.OK = 1
                dialog = gtk.Dialog.return_value
                dialog.run.side_effect = [2, failed_action, -1]
                gtk.ComboBoxText.return_value.get_active.return_value = 0
                gtk.MessageDialog.return_value.run.return_value = 1
                gi = MagicMock()
                repository = MagicMock(Gtk=gtk)
                repair_results = ['startup repaired', ValueError('synthetic failure')] if failed_action == 2 else ['startup repaired']
                with patch.dict(sys.modules, {'gi': gi, 'gi.repository': repository}), \
                     patch.object(recovery, 'inventory', return_value=[{'device': '/dev/fixture', 'size': 1000}]), \
                     patch.object(recovery, 'inspect', return_value='synthetic inspection'), \
                     patch.object(recovery, 'boot_plan', return_value={'disk': '/dev/fixture', 'esp': '/dev/fixture2'}), \
                     patch.object(recovery, 'repair', side_effect=repair_results), \
                     patch.object(recovery, 'repair_bootloader', side_effect=ValueError('Do not reboot')), \
                     patch.object(recovery.subprocess, 'Popen') as reboot:
                    recovery.show(None)
                reboot.assert_not_called()
                states = [call.args[1] for call in dialog.set_response_sensitive.call_args_list if call.args[0] == 3]
                self.assertEqual(states, [False, False, True, False])

    def test_reports_remove_credentials_and_camera_urls(self):
        report = diagnostics.redact('camera rtsp://operator:secret@192.168.1.2/live?token=abc\nPassword=secret\n'
                                    'Authorization: Bearer abc\nsetup code: 12345\nservice failed with exit 1')
        for private in ['operator', 'secret', 'abc', '12345']:
            self.assertNotIn(private, report)
        self.assertIn('service failed with exit 1', report)

    def test_parent_symlink_cannot_escape_installation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'system').symlink_to('/etc', target_is_directory=True)
            with self.assertRaises(ValueError):
                recovery.directory(root, 'system/config')
            with self.assertRaises(ValueError):
                recovery.directory(root, '../elsewhere')

    def test_invalid_device_references_are_rejected(self):
        for reference in ['/dev/sda', '/etc/passwd', '/dev/disk/by-uuid/../../sda', None]:
            with self.subTest(reference=reference), self.assertRaises(ValueError):
                recovery.device(reference)

    def test_support_writer_refuses_symlink_targets_and_parents(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'linked').symlink_to('/etc', target_is_directory=True)
            (root / 'file').symlink_to('/etc/passwd')
            for name in ['linked/new-file', 'file', '../outside']:
                with self.subTest(name=name), self.assertRaises(ValueError):
                    recovery.write_support(root, name, b'not written')

    def test_support_writer_preserves_neighbor_data_under_installer_umask(self):
        import os
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'account-data').write_bytes(b'keep me')
            previous = os.umask(0o077)
            try:
                recovery.write_support(root, 'new/support/report', b'report')
            finally:
                os.umask(previous)
            self.assertEqual((root / 'new').stat().st_mode & 0o777, 0o755)
            self.assertEqual((root / 'new/support/report').stat().st_mode & 0o777, 0o644)
            self.assertEqual((root / 'account-data').read_bytes(), b'keep me')

    def test_wrong_volume_mapping_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'system/config').mkdir(parents=True)
            config = {'layout': 1, 'mirror': False, 'slots': {'A': 'a', 'B': 'b'}, 'data_device': 'data'}
            (root / 'system/config/ab.json').write_text(json.dumps(config))
            with patch.object(recovery, 'device', side_effect=lambda ref: '/dev/' + ref), \
                 self.assertRaisesRegex(ValueError, 'mapping'):
                recovery.configuration(root, '/dev/wrong')

    def test_bad_second_slot_prevents_all_writes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = {'slots': {'A': 'a', 'B': 'b'}}
            @contextlib.contextmanager
            def mount(source, write=False):
                self.assertFalse(write, 'No writes allowed before every slot is validated')
                yield root
            with patch.object(recovery.os, 'geteuid', return_value=0), \
                 patch.object(recovery.Path, 'read_text', return_value='boot=live'), \
                 patch.object(recovery, 'mounted', side_effect=mount), \
                 patch.object(recovery, 'configuration', return_value=config), \
                 patch.object(recovery, 'device', side_effect=lambda ref: ref), \
                 patch.object(recovery, 'verify_root', side_effect=[None, ValueError('bad second slot')]), \
                 self.assertRaisesRegex(ValueError, 'bad second slot'):
                recovery.repair({'device': 'data'})

    def test_repair_refuses_running_installed_os(self):
        with patch.object(recovery.os, 'geteuid', return_value=0), \
             patch.object(recovery.Path, 'read_text', return_value='root=/dev/vda3 rauc.slot=A'), \
             self.assertRaisesRegex(ValueError, 'live USB'):
            recovery.repair({'device': 'data'})

    def test_bootloader_repair_refuses_running_installed_os(self):
        with patch.object(recovery.os, 'geteuid', return_value=0), \
             patch.object(recovery.Path, 'read_text', return_value='root=/dev/vda3 rauc.slot=A'), \
             patch.object(recovery, 'run') as command, \
             self.assertRaisesRegex(ValueError, 'live USB'):
            recovery.repair_bootloader({'device': 'data'})
        command.assert_not_called()

    def test_bootstrap_loads_menu_from_installer_recorded_efi_volume(self):
        script = recovery.grub_bootstrap('1073-D84E')
        self.assertIn('search --no-floppy --fs-uuid --set=root 1073-D84E', script)
        self.assertIn('set prefix=($root)/grub', script)
        self.assertIn('configfile $prefix/grub.cfg', script)
        with self.assertRaises(ValueError):
            recovery.grub_bootstrap('1073-D84E; chainloader (hd1)')

    def test_root_fallback_tries_every_recorded_efi_volume(self):
        script = recovery.grub_fallback_bootstrap(['1073-D84E', '22AA-44BB'])
        self.assertIn('search --no-floppy --fs-uuid --set=plainnvr_boot 1073-D84E', script)
        self.assertIn('search --no-floppy --fs-uuid --set=plainnvr_boot 22AA-44BB', script)
        self.assertIn('configfile $prefix/grub.cfg', script)
        with self.assertRaises(ValueError):
            recovery.grub_fallback_bootstrap(['1073-D84E; halt'])
