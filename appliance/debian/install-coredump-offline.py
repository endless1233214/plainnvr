#!/usr/bin/python3
"""Configure the reviewed collector only after policy preparation in an offline root."""
import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(filename))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


policy = module('plainnvr_coredump_policy', 'prepare-coredump.py')
clean = module('plainnvr_core_artifacts', 'check-no-cores.py')


def check_offline(root, mountinfo=None):
    root = policy.offline_root(root)
    data = Path('/proc/self/mountinfo').read_text() if mountinfo is None else mountinfo
    for line in data.splitlines():
        # mountinfo escapes spaces, tabs, newlines and backslashes in mountpoints.
        field = line.split()[4]
        for escaped, literal in ((r'\040', ' '), (r'\011', '\t'), (r'\012', '\n'), (r'\134', '\\')):
            field = field.replace(escaped, literal)
        mounted = Path(field)
        if mounted != root and root in mounted.parents:
            raise ValueError('Unmount all descendants before offline collector configuration.')
    for relative in ('proc/sys', 'run/systemd/system'):
        path = policy.safe_path(root, relative)
        if path.exists():
            raise ValueError('Live kernel/service-manager state is prohibited in offline staging.')
    clean.check(root)
    return root


def install(root, package):
    root = check_offline(root)
    package = Path(package).resolve(strict=True)
    vendor = policy.vendor_files(package)
    templates = Path(__file__).resolve().parents[1] / 'coredump'
    policy.prepare(root, templates, vendor)
    # The root is unmounted and has no live /proc or systemd manager. Postinst
    # reads the already-managed sysctl file; it cannot reach the builder's sysctls.
    temporary_root = policy.safe_path(root, 'tmp')
    temporary_root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='plainnvr-collector-', dir=temporary_root) as work:
        target = Path(work) / package.name
        shutil.copyfile(package, target)
        subprocess.run(['chroot', str(root), 'dpkg', '--install', '/' + str(target.relative_to(root))],
                       env={**os.environ, 'SYSTEMD_OFFLINE': '1', 'DEBIAN_FRONTEND': 'noninteractive'}, check=True)
    policy.prepare(root, templates, vendor, check=True)
    status = policy.command('dpkg-query', f'--admindir={root}/var/lib/dpkg', '-W',
                            '-f=${db:Status-Abbrev}\t${Version}', 'systemd-coredump')
    if status != 'ii \t' + policy.PACKAGE_VERSION:
        raise ValueError('Collector did not reach the reviewed configured state.')
    audit = policy.command('dpkg', f'--root={root}', '--audit')
    if audit:
        raise ValueError('Offline package audit requires review: ' + audit)
    clean.check(root)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True)
    parser.add_argument('--package', required=True)
    args = parser.parse_args()
    try:
        install(args.root, args.package)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, str(exc) + '\n')
