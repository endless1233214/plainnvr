"""Ordinary staging fixtures only; never create process dumps or run a collector."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

DIRECTORY = Path(__file__).resolve().parents[1] / 'debian'
SPEC = importlib.util.spec_from_file_location('collector_install', DIRECTORY / 'install-coredump-offline.py')
installer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(installer)


class CoredumpArtifacts(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='plainnvr-core-artifact-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def test_clean_empty_collector_store(self):
        (self.root / 'var/lib/systemd/coredump').mkdir(parents=True)
        installer.clean.check(self.root)

    def test_any_collected_store_entry_rejected(self):
        store = self.root / 'var/lib/systemd/coredump'
        store.mkdir(parents=True)
        (store / 'synthetic-placeholder.zst').write_bytes(b'not a core')
        with self.assertRaisesRegex(ValueError, 'Collected core'):
            installer.clean.check(self.root)

    def test_redirected_store_rejected(self):
        store = self.root / 'var/lib/systemd'
        store.mkdir(parents=True)
        (store / 'coredump').symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'redirected'):
            installer.clean.check(self.root)

    def test_elf_core_type_rejected_for_both_byte_orders(self):
        for order, identification in [('little', 1), ('big', 2)]:
            with self.subTest(order=order):
                header = bytearray(18)
                header[:4] = b'\x7fELF'
                header[5] = identification
                header[16:18] = (4).to_bytes(2, order)
                (self.root / 'arbitrary-name').write_bytes(header)
                with self.assertRaisesRegex(ValueError, 'ELF core'):
                    installer.clean.check(self.root)

    def test_regular_runtime_elf_and_core_named_source_are_allowed(self):
        header = bytearray(18)
        header[:4] = b'\x7fELF'
        header[5] = 1
        header[16:18] = (3).to_bytes(2, 'little')
        (self.root / 'program').write_bytes(header)
        (self.root / 'core.py').write_text('# Ordinary source, not a diagnostic dump.\n')
        installer.clean.check(self.root)

    def test_mounted_descendants_rejected_before_configuration(self):
        info = f'1 2 0:1 / {self.root}/proc rw - proc proc rw\n'
        with self.assertRaisesRegex(ValueError, 'Unmount all descendants'):
            installer.check_offline(self.root, info)

    def test_live_manager_or_sysctl_tree_rejected(self):
        for relative in ('proc/sys', 'run/systemd/system'):
            path = self.root / relative
            path.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, 'Live kernel'):
                installer.check_offline(self.root, '')
            path.rmdir()

    def test_root_mount_itself_allowed_but_not_escaped_child_mount(self):
        info = f'1 2 0:1 / {self.root} rw - ext4 fixture rw\n'
        installer.check_offline(self.root, info)
        escaped = str(self.root / 'has space').replace(' ', r'\040')
        with self.assertRaisesRegex(ValueError, 'Unmount all descendants'):
            installer.check_offline(self.root, f'1 2 0:1 / {escaped} rw - tmpfs tmpfs rw\n')


if __name__ == '__main__':
    unittest.main()
