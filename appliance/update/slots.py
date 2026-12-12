"""Prepare an installed root and boot payload without touching recordings."""
import hashlib
import os
import re
import shutil
import stat
import tempfile
from pathlib import Path
from common import run, save, load, esp_mounts

LIB = '/usr/lib/plainnvr/update'
# The published 0.2.1–0.2.3 and private revision 17 share this boot generator.
LEGACY_BOOT_GENERATOR_SHA256 = 'ab282580b8b7c1547c8c266278d4c0bb6cd7eb07b9f6a8fec2bf27e634111aed'
LEGACY_LINUX_LINE = b'  linux $prefix/slots/{slot}/vmlinuz root=UUID={roots[slot]} ro rauc.slot={slot} panic=30'
KSMBD_LINUX_LINE = LEGACY_LINUX_LINE + b' module_blacklist=ksmbd'
# Only appliance-managed machine configuration is copied between OS versions.
MACHINE_PATHS = ['etc/hostname', 'etc/hosts', 'etc/machine-id', 'etc/ssh',
                 'etc/systemd/network', 'etc/localtime', 'etc/timezone',
                 'etc/default/locale', 'etc/default/keyboard', 'etc/mdadm/mdadm.conf',
                 'etc/network/interfaces', 'etc/resolv.conf',
                 'etc/systemd/system/plainnvr-kiosk@tty1.service.d',
                 'etc/zfs/zpool.cache', 'etc/systemd/system/plainnvr.service.d/storage.conf']


def copy_machine(root, source=Path('/')):
    root = Path(root)
    paths = MACHINE_PATHS + [str(p.relative_to(source)) for p in
                            (source / 'etc/systemd/system').glob('srv-plainnvr*.mount')]
    for name in paths:
        src, dst = source / name, root / name
        if not src.exists() and not src.is_symlink(): continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir() and not src.is_symlink():
            if dst.exists(): shutil.rmtree(dst)
            shutil.copytree(src, dst, symlinks=True)
        else:
            dst.unlink(missing_ok=True)
            if src.is_symlink(): dst.symlink_to(os.readlink(src))
            else: shutil.copy2(src, dst)
    for unit in ['ssh.service', 'zfs-import-cache.service', 'zfs-mount.service', 'zfs.target']:
        enabled = subprocess_enabled(unit)
        run('systemctl', '--root', root, 'enable' if enabled else 'disable', unit, check=False)
    for mount in (root / 'etc/systemd/system').glob('srv-plainnvr*.mount'):
        run('systemctl', '--root', root, 'enable', mount.name)
    for directory in ('srv/plainnvr-storage', 'srv/plainnvr-volumes'):
        (root / directory).mkdir(parents=True, exist_ok=True)
    # Mount targets must exist before their generated mount units run.
    for path in (source / 'srv/plainnvr-volumes').glob('*'):
        if path.is_dir(): (root / 'srv/plainnvr-volumes' / path.name).mkdir(exist_ok=True)


def subprocess_enabled(unit):
    return run('systemctl', 'is-enabled', unit, check=False) == 'enabled'


def fstab(config, slot, original=''):
    lines = [f'{config["slots"][slot]} / ext4 defaults,errors=remount-ro 0 1',
             f'{config["data_device"]} /persist ext4 defaults 0 2',
             '/persist/nvr /var/lib/plainnvr none bind 0 0']
    for line in original.splitlines():
        fields = line.split()
        if len(fields) >= 4 and not line.startswith('#') and fields[1].startswith('/srv/plainnvr'):
            lines.append(line)
    return '\n'.join(lines) + '\n'


def configure_root(root, config, slot, original_fstab=''):
    root = Path(root)
    # Factory files may come from a Windows/SMB checkout. Never carry writable
    # root/parent directories into a slot (OpenSSH also rejects that layout).
    for directory in ('', 'etc', 'usr', 'usr/lib', 'var', 'var/lib', 'opt'):
        path = root / directory
        path.mkdir(parents=True, exist_ok=True)
        path.chmod(0o755)
        os.chown(path, 0, 0)
    # rsync intentionally excludes mounted runtime trees during installation.
    # Keep their empty mount targets in the cloned and update-installed roots.
    for directory in ('persist', 'dev', 'proc', 'sys', 'run', 'tmp', 'var/tmp', 'var/lib/plainnvr'):
        (root / directory).mkdir(parents=True, exist_ok=True)
    for directory in ('tmp', 'var/tmp'):
        (root / directory).chmod(0o1777)
    (root / 'persist').chmod(0o711)
    for name, target in [('etc/plainnvr', '/persist/system/config'),
                         ('var/lib/plainnvr-setup', '/persist/system/setup'),
                         ('var/lib/plainnvr-control', '/persist/system/control')]:
        path = root / name
        if path.is_dir() and not path.is_symlink(): shutil.rmtree(path)
        else: path.unlink(missing_ok=True)
        path.symlink_to(target)
    (root / 'etc/fstab').write_text(fstab(config, slot, original_fstab))
    (root / 'etc/rauc').mkdir(exist_ok=True)
    (root / 'etc/rauc/system.conf').write_text(
        '[system]\ncompatible=plainnvr-os-amd64-ab-v1\nbootloader=custom\n'
        'data-directory=/persist/system/rauc\nmountprefix=/run/rauc\nbundle-formats=verity\n'
        '[keyring]\npath=' + LIB + '/release.pem\n'
        '[handlers]\nbootloader-custom-backend=' + LIB + '/boot.py\n'
        '[slot.rootfs.0]\ndevice=' + config['slots']['A'] + '\ntype=ext4\nbootname=A\n'
        '[slot.rootfs.1]\ndevice=' + config['slots']['B'] + '\ntype=ext4\nbootname=B\n')
    for unit in ['plainnvr-ab-prepare.service', 'plainnvr-ab-health.service']:
        run('systemctl', '--root', root, 'enable', unit)
    for unit in ['plainnvr.service', 'plainnvr-setup.service', 'plainnvr-control.service',
                 'plainnvr-kiosk@tty1.service']:
        directory = root / 'etc/systemd/system' / (unit + '.d')
        directory.mkdir(parents=True, exist_ok=True)
        text = '[Unit]\nRequires=plainnvr-ab-prepare.service\nAfter=plainnvr-ab-prepare.service\n'
        if unit == 'plainnvr-kiosk@tty1.service':
            # The display must still offer diagnostics if A/B preparation fails.
            text = '[Unit]\nAfter=plainnvr-ab-prepare.service\n'
        if unit == 'plainnvr-control.service':
            # systemd StateDirectory refuses symlinks. The installer already
            # owns/creates this directory on the required persistent volume.
            text += '[Service]\nStateDirectory=\n'
        (directory / 'ab.conf').write_text(text)
    directory = root / 'etc/systemd/system/rauc.service.d'
    directory.mkdir(parents=True, exist_ok=True)
    (directory / 'ab.conf').write_text('[Unit]\nRequiresMountsFor=/persist\n')
    for unit in ['networking.service', 'ssh.socket']:
        run('systemctl', '--root', root, 'disable', unit, check=False)
    for unit in ['systemd-networkd.service', 'systemd-resolved.service']:
        run('systemctl', '--root', root, 'enable', unit)
    run('systemctl', '--root', root, 'disable', 'plainnvr-boot-mirror.service', check=False)
    # Updates are whole system images; apt hooks must never overwrite A/B GRUB.
    for path in ['etc/kernel/postinst.d/zz-plainnvr-boot-mirror', 'etc/apt/apt.conf.d/99plainnvr-boot-mirror']:
        (root / path).unlink(missing_ok=True)
    # Remove builder/live-only configuration from both the ISO-installed and
    # update-installed root. These services remain on the live ISO itself.
    for unit in ['plainnvr-live-installer.service', 'rsync.service']:
        run('systemctl', '--root', root, 'disable', unit, check=False)


def grub_config(config):
    roots = {slot: run('blkid', '-s', 'UUID', '-o', 'value', device)
             for slot, device in config['slots'].items()}
    if any(not re.fullmatch(r'[a-fA-F0-9-]+', value) for value in roots.values()):
        raise RuntimeError('Missing root filesystem identity.')
    text = '''insmod fat
insmod part_gpt
insmod linux
terminal_input console
terminal_output console
set timeout=5
set default=A
set ORDER="A B"
set A_OK=1
set A_TRY=0
set B_OK=0
set B_TRY=0
set PENDING=none
load_env --file=$prefix/grubenv
for slot in $ORDER; do
  if [ "$slot" = "A" -a "$A_OK" = "1" -a "$A_TRY" = "0" ]; then
    set default=A
    break
  fi
  if [ "$slot" = "B" -a "$B_OK" = "1" -a "$B_TRY" = "0" ]; then
    set default=B
    break
  fi
done
'''
    # Apply the server block to the previous slot as well as the incoming slot.
    for slot in ('A', 'B'):
        text += f'''menuentry 'PlainNVR OS — system {slot}' --id {slot} {{
  if [ "$PENDING" = "{slot}" ]; then
    set {slot}_TRY=1
    if ! save_env --file=$prefix/grubenv {slot}_TRY; then
      echo 'Cannot record trial boot. Restart and select the previous system.'
      sleep 10
      halt
    fi
  fi
  linux $prefix/slots/{slot}/vmlinuz root=UUID={roots[slot]} ro rauc.slot={slot} panic=30 module_blacklist=ksmbd
  initrd $prefix/slots/{slot}/initrd
}}
'''
    return text


def copy_kernel(root, slot, mount):
    boot = Path(root) / 'boot'
    kernels = sorted(boot.glob('vmlinuz-*'), key=lambda p: p.stat().st_mtime)
    if not kernels: raise RuntimeError('The new image has no kernel.')
    kernel = kernels[-1]
    initrd = boot / kernel.name.replace('vmlinuz-', 'initrd.img-')
    if not initrd.is_file(): raise RuntimeError('The new image has no initramfs.')
    destination = mount / 'grub/slots' / slot
    destination.mkdir(parents=True, exist_ok=True)
    for source, name in [(kernel, 'vmlinuz'), (initrd, 'initrd')]:
        temporary = destination / (name + '.new')
        shutil.copyfile(source, temporary)
        with temporary.open('rb') as stream: os.fsync(stream.fileno())
        os.replace(temporary, destination / name)
    os.sync()


def preserve_ksmbd_boot_policy(root):
    """Keep the older slot's GRUB generator from clearing the kernel block."""
    path = Path(root) / LIB.lstrip('/') / 'slots.py'
    metadata = path.lstat()
    if not stat.S_ISREG(metadata.st_mode):
        raise RuntimeError(f'Invalid PlainNVR boot generator: {path}')
    source = path.read_bytes()
    if source.splitlines().count(KSMBD_LINUX_LINE) == 1:
        return
    if (hashlib.sha256(source).hexdigest() != LEGACY_BOOT_GENERATOR_SHA256
            or source.splitlines().count(LEGACY_LINUX_LINE) != 1):
        raise RuntimeError(f'Unknown PlainNVR boot generator: {path}')
    updated = source.replace(LEGACY_LINUX_LINE + b'\n', KSMBD_LINUX_LINE + b'\n', 1)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        staged = Path(stream.name)
        try:
            os.fchown(stream.fileno(), metadata.st_uid, metadata.st_gid)
            os.fchmod(stream.fileno(), stat.S_IMODE(metadata.st_mode))
            stream.write(updated)
            stream.flush()
            os.fsync(stream.fileno())
            os.replace(staged, path)
            directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            staged.unlink(missing_ok=True)


def refresh_boot(config, root, slot):
    text = grub_config(config)
    with esp_mounts(config) as mounts:
        # Rollback can run from either root. Migrate its generator before
        # writing the shared menus or allowing RAUC to select the next slot.
        preserve_ksmbd_boot_policy('/')
        preserve_ksmbd_boot_policy(root)
        for mount in mounts:
            copy_kernel(root, slot, mount)
            path = mount / 'grub/grub.cfg'
            temporary = path.with_suffix('.new')
            temporary.write_text(text)
            os.replace(temporary, path)
            os.sync()
