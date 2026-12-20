#!/usr/bin/python3
"""Prepare bounded core collection in an offline root; never install or start it."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

PACKAGE_VERSION = '257.13-1~deb13u1'
PACKAGE_SHA256 = '37cbea4723c82a9a23f9984ed09319d0ace48eee8e8bde4b9c556d91c1cfaed6'
SYSCTL = 'usr/lib/sysctl.d/50-coredump.conf'
MANAGED = {
    SYSCTL: '50-coredump.conf',
    'usr/lib/systemd/coredump.conf.d/30-plainnvr.conf': '30-plainnvr-coredump.conf',
    'usr/lib/systemd/system/systemd-coredump@.service.d/30-plainnvr.conf': '30-plainnvr-coredump-service.conf',
    'usr/lib/systemd/system/systemd-coredump.socket.d/30-plainnvr.conf': '30-plainnvr-coredump-socket.conf',
    'usr/lib/systemd/system/plainnvr-coredump.slice': 'plainnvr-coredump.slice',
    'usr/lib/systemd/system.conf.d/30-plainnvr-coredump.conf': '30-plainnvr-core-limits.conf',
    'usr/lib/systemd/user.conf.d/30-plainnvr-coredump.conf': '30-plainnvr-core-limits.conf',
    'etc/security/limits.d/30-plainnvr-coredump.conf': '30-plainnvr-core-pam-limits.conf',
}
POLICY = 'usr/lib/plainnvr/coredump-policy.json'
SYSCTL_KEYS = {'kernel.core_pattern', 'kernel.core_pipe_limit', 'fs.suid_dumpable'}
# Bound to authenticated systemd 257.13-1~deb13u1, SHA-256
# ee81302a1d5b7434762b6e784a572854d4b6cf6235e33e2d104ad4e1cae71ab4.
# These are Debian's unchanged soft-zero/hard-infinity defaults, not owner overrides.
BASELINE_DEFAULTS = {
    'usr/lib/sysctl.d/10-coredump-debian.conf': '3d5c444546b233789f329861de2561afa8cd58340ef70aa81ca0ccbbd5a55068',
    'etc/security/limits.d/10-coredump-debian.conf': 'f4ac5b01865241e90f26cfb4e483b04ff80eb231d3b9fe8ad7057b498dd8f58e',
    'usr/lib/systemd/system.conf.d/10-coredump-debian.conf': '0600cca2c44aaca9b295d260bc15be83dbb3eada10110b6882fee2645294f4f0',
    'usr/lib/systemd/user.conf.d/10-coredump-debian.conf': '0600cca2c44aaca9b295d260bc15be83dbb3eada10110b6882fee2645294f4f0',
}


def command(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout.strip()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def exact_file(path, data):
    return (path.is_file() and not path.is_symlink() and path.read_bytes() == data
            and path.stat().st_mode & 0o777 == 0o644
            and path.stat().st_uid == 0 and path.stat().st_gid == 0)


def offline_root(value):
    root = Path(value).resolve(strict=True)
    if not root.is_dir() or root == Path('/'):
        raise ValueError('An explicit offline staging root is required; / is prohibited.')
    return root


def safe_path(root, relative):
    path = root / relative
    for candidate in [path, *path.parents]:
        if candidate == root:
            break
        if candidate.is_symlink():
            raise ValueError(f'Review linked configuration before integration: {relative}')
    return path


def vendor_files(package):
    data = Path(package).read_bytes()
    if sha(data) != PACKAGE_SHA256:
        raise ValueError('Collector package does not match the reviewed SHA-256.')
    fields = command('dpkg-deb', '-f', str(package), 'Package', 'Version', 'Architecture')
    expected = f'Package: systemd-coredump\nVersion: {PACKAGE_VERSION}\nArchitecture: amd64'
    if fields != expected:
        raise ValueError('Unexpected collector package identity.')
    archive = subprocess.run(['dpkg-deb', '--fsys-tarfile', str(package)],
                             check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(archive), mode='r:') as tar:
        return {member.name.removeprefix('./'): tar.extractfile(member).read()
                for member in tar if member.isfile()}


def active_lines(path):
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith(('#', ';', '[')):
            yield line


def check_conflicts(root, wanted, vendor):
    """Reject owner overrides before making any directory, diversion or file."""
    for relative, content in wanted.items():
        path = safe_path(root, relative)
        if path.exists() and path.read_bytes() != content:
            if relative != SYSCTL or path.read_bytes() != vendor[SYSCTL]:
                raise ValueError(f'Existing configuration differs: {relative}')
    diverted = safe_path(root, SYSCTL + '.distrib')
    if diverted.exists() and diverted.read_bytes() != vendor[SYSCTL]:
        raise ValueError('Preserved vendor sysctl changed; reopen the package review.')

    candidates = set()
    for prefix in ('etc', 'run', 'usr/lib', 'usr/local/lib'):
        candidates.update((root / prefix / 'sysctl.d').glob('*.conf'))
        for name in ('system', 'user', 'coredump'):
            candidates.update((root / prefix / 'systemd' / (name + '.conf.d')).glob('*.conf'))
            path = root / prefix / 'systemd' / (name + '.conf')
            if path.exists() or path.is_symlink():
                candidates.add(path)
        for unit in ('systemd-coredump@.service', 'systemd-coredump.socket', 'plainnvr-coredump.slice'):
            candidates.update((root / prefix / 'systemd/system' / (unit + '.d')).glob('*.conf'))
            path = root / prefix / 'systemd/system' / unit
            if path.exists() or path.is_symlink():
                candidates.add(path)
    for path in (root / 'etc/sysctl.conf', root / 'etc/security/limits.conf'):
        if path.exists() or path.is_symlink():
            candidates.add(path)
    candidates.update((root / 'etc/security/limits.d').glob('*.conf'))

    for path in sorted(candidates):
        relative = path.relative_to(root).as_posix()
        # A conventional relative /etc/sysctl.d link can refer to sysctl.conf.
        # Resolve only within this staging root; never read a host absolute link.
        resolved = path.resolve(strict=True)
        if not resolved.is_relative_to(root):
            raise ValueError(f'Configuration link escapes staging root: {relative}')
        if relative in wanted and path.read_bytes() == wanted[relative]:
            continue
        if relative in vendor and path.read_bytes() == vendor[relative]:
            continue
        if (relative in BASELINE_DEFAULTS and sha(path.read_bytes()) == BASELINE_DEFAULTS[relative]
                and exact_file(path, path.read_bytes())):
            continue
        for line in active_lines(path):
            key = line.split('=', 1)[0].strip().lstrip('-').replace('/', '.')
            if key in SYSCTL_KEYS or key == 'DefaultLimitCORE':
                raise ValueError(f'Owner core policy requires review: {relative}')
            if '/security/limits' in relative and re.search(r'^\S+\s+(soft|hard|-)\s+core\s+', line):
                raise ValueError(f'Owner PAM core limit requires review: {relative}')
            if 'coredump.conf' in relative or '/systemd-coredump' in relative or '/plainnvr-coredump.slice' in relative:
                raise ValueError(f'Owner collector configuration requires review: {relative}')


def atomic_write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.' + path.name + '.', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
            os.fchmod(stream.fileno(), 0o644)
            os.fchown(stream.fileno(), 0, 0)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def prepare(root, templates, vendor, check=False):
    root = offline_root(root)
    if os.geteuid() != 0:
        raise ValueError('Root ownership must be applied in disposable/offline staging.')
    for package in ('systemd', 'libsystemd-shared:amd64'):
        status = command('dpkg-query', f'--admindir={root}/var/lib/dpkg',
                         '-W', '-f=${db:Status-Abbrev}\t${Version}', package)
        if status != 'ii \t' + PACKAGE_VERSION:
            raise ValueError(f'Unreviewed installed runtime: {package}')
    wanted = {relative: (Path(templates) / name).read_bytes() for relative, name in MANAGED.items()}
    if b'fs.suid_dumpable=0\n' not in wanted[SYSCTL] or b'fs.suid_dumpable=2' in wanted[SYSCTL]:
        raise ValueError('The existing no-SUID-dump policy must be preserved.')
    check_conflicts(root, wanted, vendor)
    policy_path = safe_path(root, POLICY)
    metadata = {'package': 'systemd-coredump', 'version': PACKAGE_VERSION,
                'package_sha256': PACKAGE_SHA256, 'vendor_sysctl_sha256': sha(vendor[SYSCTL]),
                'baseline_default_sha256s': BASELINE_DEFAULTS,
                'managed_files': {path: sha(data) for path, data in wanted.items()},
                'scope': 'Managed offline policy; no service or sysctl application by this tool.'}
    policy = (json.dumps(metadata, indent=2, sort_keys=True) + '\n').encode()
    if policy_path.exists() and not exact_file(policy_path, policy):
        raise ValueError('Existing policy record changed; review before replacing it.')
    diversion = command('dpkg-divert', f'--root={root}', '--listpackage', '/' + SYSCTL)
    true_name = command('dpkg-divert', f'--root={root}', '--truename', '/' + SYSCTL)
    if diversion and (diversion != 'LOCAL' or true_name != '/' + SYSCTL + '.distrib'):
        raise ValueError('Existing collector diversion belongs to another policy.')
    if check:
        if diversion != 'LOCAL' or not policy_path.exists():
            raise ValueError('Collector policy has not been prepared.')
        if not exact_file(safe_path(root, SYSCTL + '.distrib'), vendor[SYSCTL]):
            raise ValueError('Preserved vendor policy missing, changed or incorrectly owned.')
        if not exact_file(policy_path, policy):
            raise ValueError('Policy metadata missing, changed or incorrectly owned.')
        for relative, data in wanted.items():
            path = safe_path(root, relative)
            if not exact_file(path, data):
                raise ValueError(f'Managed policy missing, changed or writable: {relative}')
        return metadata
    if not diversion:
        command('dpkg-divert', f'--root={root}', '--local', '--rename',
                '--divert', '/' + SYSCTL + '.distrib', '--add', '/' + SYSCTL)
    # Retain the authenticated original even when preparing before package unpack.
    # Package unpack writes the same bytes to the already declared diverted path.
    atomic_write(safe_path(root, SYSCTL + '.distrib'), vendor[SYSCTL])
    for relative, data in wanted.items():
        atomic_write(safe_path(root, relative), data)
    atomic_write(policy_path, policy)
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True)
    parser.add_argument('--package', required=True, help='Exact authenticated collector .deb')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    templates = Path(__file__).resolve().parents[1] / 'coredump'
    try:
        print(json.dumps(prepare(args.root, templates, vendor_files(args.package), args.check), indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, str(exc) + '\n')


if __name__ == '__main__':
    main()
