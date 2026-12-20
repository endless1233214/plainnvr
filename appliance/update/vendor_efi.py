"""Install the packaged Debian EFI chain; never change firmware trust policy."""
import hashlib
from pathlib import Path


def vendor_efi_images(root=Path('/')):
    """Require the packaged Debian chain before any fresh-install disk changes.

    grub-install can silently use an unsigned image when its signed input is
    missing, even with --uefi-secure-boot. Package provenance is checked by the
    release build; these digests bind the copies installed on every ESP.
    """
    paths = {
        'shim': 'usr/lib/shim/shimx64.efi.signed',
        'grub': 'usr/lib/grub/x86_64-efi-signed/grubx64.efi.signed',
        'manager': 'usr/lib/shim/mmx64.efi.signed',
    }
    images = {}
    for name, relative in paths.items():
        path = Path(root) / relative
        if not path.is_file() or path.stat().st_size == 0:
            raise RuntimeError(f'Missing required Debian signed EFI image: {relative}')
        images[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return images


def install_vendor_efi(destination, images, register=False, *, run):
    """Install vendor images without changing firmware Secure Boot policy."""
    destination = Path(destination)
    targets = [('BOOT', 'BOOTX64.EFI', ['--removable', '--no-nvram'])]
    if register:
        targets.append(('PlainNVR', 'shimx64.efi', ['--bootloader-id=PlainNVR']))
    for directory, loader, options in targets:
        run('grub-install', '--target=x86_64-efi', '--efi-directory=' + str(destination),
            '--boot-directory=' + str(destination), '--uefi-secure-boot', *options)
        for filename, name in ((loader, 'shim'), ('grubx64.efi', 'grub'), ('mmx64.efi', 'manager')):
            installed = destination / 'EFI' / directory / filename
            if (installed.is_symlink() or not installed.is_file()
                    or hashlib.sha256(installed.read_bytes()).hexdigest() != images[name]):
                raise RuntimeError(f'Installed EFI image does not match Debian vendor input: {installed}')
