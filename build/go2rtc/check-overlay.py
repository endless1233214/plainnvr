#!/usr/bin/env python3
"""Validate the source-free go2rtc overlay before downloading/building upstream."""
import re
import sys
from pathlib import Path

REQUIRED = {
    'github.com/expr-lang/expr', 'github.com/gorilla/websocket',
    'github.com/pion/webrtc/v4', 'github.com/pion/rtp',
    'github.com/eclipse/paho.mqtt.golang', 'golang.org/x/net',
    'golang.org/x/crypto',
}

def validate(directory):
    directory = Path(directory)
    text = (directory / 'go.mod').read_text()
    if not re.search(r'^module github\.com/AlexxIT/go2rtc\s*$', text, re.M):
        raise ValueError('wrong upstream module identity')
    if re.search(r'^\s*(replace|exclude)\b', text, re.M):
        raise ValueError('replacement/exclusion requires explicit security review')
    dependencies = {}
    for name, version in re.findall(r'^\s*([^\s()]+)\s+(v\S+)\s*(?://.*)?$', text, re.M):
        if name in dependencies:
            raise ValueError('duplicate module: ' + name)
        dependencies[name] = version
    missing = REQUIRED - dependencies.keys()
    if missing:
        raise ValueError('missing locked dependencies: ' + ', '.join(sorted(missing)))
    version = dependencies['github.com/expr-lang/expr']
    parsed = re.fullmatch(r'v(\d+)\.(\d+)\.(\d+)', version)
    if not parsed or tuple(map(int, parsed.groups())) < (1, 18, 2):
        raise ValueError('CVE-2026-160397 requires reviewed Expr >= v1.18.2')
    sums = {}
    for line in (directory / 'go.sum').read_text().splitlines():
        fields = line.split()
        if len(fields) != 3 or not re.fullmatch(r'h1:[A-Za-z0-9+/]{43}=', fields[2]):
            raise ValueError('malformed go.sum record')
        key = tuple(fields[:2])
        if key in sums and sums[key] != fields[2]:
            raise ValueError('conflicting checksum: ' + ' '.join(key))
        sums[key] = fields[2]
    for name, version in dependencies.items():
        for suffix in ('', '/go.mod'):
            if (name, version + suffix) not in sums:
                raise ValueError('missing checksum: ' + name + ' ' + version + suffix)
    return dependencies

if __name__ == '__main__':
    try:
        locked = validate(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
    except (OSError, ValueError) as error:
        raise SystemExit('Invalid go2rtc overlay: ' + str(error))
    print('Validated go2rtc overlay:', len(locked), 'modules; Expr', locked['github.com/expr-lang/expr'])
