#!/usr/bin/python3
"""Reject collected diagnostics in clean factory roots before artifact packing."""
import argparse
import os
from pathlib import Path
import stat


def check(root):
    root = Path(root).resolve(strict=True)
    if root == Path('/') or not root.is_dir():
        raise ValueError('An explicit offline factory root is required.')
    store = root / 'var/lib/systemd/coredump'
    for part in (root / 'var', root / 'var/lib', root / 'var/lib/systemd', store):
        if part.is_symlink():
            raise ValueError('Collector storage must not be redirected in factory staging.')
    if store.exists() and (not store.is_dir() or any(store.iterdir())):
        raise ValueError('Collected core diagnostics must not enter release artifacts.')
    # Cover pre-collector current-directory dumps as well as the managed store.
    # Read only ELF identification/type, never map or execute staged files.
    for directory, _, files in os.walk(root, followlinks=False):
        for name in files:
            path = Path(directory) / name
            if not stat.S_ISREG(path.lstat().st_mode):
                continue
            with path.open('rb') as stream:
                header = stream.read(18)
            if len(header) == 18 and header[:4] == b'\x7fELF' and header[5] in (1, 2):
                order = 'little' if header[5] == 1 else 'big'
                if int.from_bytes(header[16:18], order) == 4:
                    raise ValueError(f'ELF core diagnostics found in factory staging: {path.relative_to(root)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root')
    args = parser.parse_args()
    try:
        check(args.root)
    except (ValueError, OSError) as exc:
        parser.exit(1, str(exc) + '\n')
