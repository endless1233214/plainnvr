"""Reconcile only the incoming system slot with the installed appliance identity.

The persistent recording tree and the booted rollback slot are never modified.
The plan lives in the incoming slot so an interrupted hook can resume there;
RAUC also re-extracts a clean root on a new installation attempt.
"""
import json
import os
import stat
import tempfile
from pathlib import Path


PLAN = Path('usr/lib/plainnvr/update/.identity-reconciliation.json')


def _entries(path):
    rows = {}
    for line in path.read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        fields = line.split(':')
        if len(fields) < 4 or fields[0] in rows:
            raise RuntimeError(f'Invalid account database: {path}')
        rows[fields[0]] = fields
    return rows


def _number(rows, name, field):
    if name not in rows:
        raise RuntimeError(f'Missing account: {name}')
    return int(rows[name][field])


def _write_field(path, name, field, expected, replacement):
    data = path.read_text()
    lines = data.splitlines(keepends=True)
    found = 0
    for index, line in enumerate(lines):
        fields = line.rstrip('\n').split(':')
        if fields[0] != name:
            continue
        found += 1
        actual = int(fields[field])
        if actual == replacement:
            return
        if actual != expected:
            raise RuntimeError(f'Unexpected {name} identity in {path}')
        fields[field] = str(replacement)
        lines[index] = ':'.join(fields) + ('\n' if line.endswith('\n') else '')
    if found != 1:
        raise RuntimeError(f'Ambiguous account {name} in {path}')
    metadata = path.lstat()
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1 or os.listxattr(path):
        raise RuntimeError(f'Unsafe account database: {path}')
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as stream:
        staged = Path(stream.name)
        try:
            os.fchmod(stream.fileno(), stat.S_IMODE(metadata.st_mode))
            os.fchown(stream.fileno(), metadata.st_uid, metadata.st_gid)
            stream.write(''.join(lines))
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            staged.unlink(missing_ok=True)
            raise
    os.replace(staged, path)
    descriptor = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _walk(root):
    device = root.lstat().st_dev
    pending = [root]
    while pending:
        path = pending.pop()
        metadata = path.lstat()
        if metadata.st_dev != device:
            raise RuntimeError(f'Unexpected mount in inactive root: {path}')
        yield path, metadata
        if stat.S_ISDIR(metadata.st_mode):
            with os.scandir(path) as entries:
                pending.extend(Path(entry.path) for entry in entries)


def _owned_ids(root):
    users, groups = set(), set()
    for _, metadata in _walk(root):
        users.add(metadata.st_uid)
        groups.add(metadata.st_gid)
    return users, groups


def _free_id(used):
    for candidate in range(60000, 65000):
        if candidate not in used:
            return candidate
    raise RuntimeError('No free service-account relocation ID')


def _move_ownership(root, field, old, new):
    count = 0
    for path, metadata in _walk(root):
        actual = metadata.st_uid if field == 'uid' else metadata.st_gid
        if actual != old:
            continue
        if metadata.st_mode & (stat.S_ISUID | stat.S_ISGID):
            raise RuntimeError(f'Privileged package-owned file needs review: {path}')
        if 'security.capability' in os.listxattr(path, follow_symlinks=False):
            raise RuntimeError(f'Capability-bearing file needs review: {path}')
        os.lchown(path, new if field == 'uid' else -1,
                  new if field == 'gid' else -1)
        count += 1
    if count:
        os.sync()
    return count


def _save_plan(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as stream:
        staged = Path(stream.name)
        os.fchmod(stream.fileno(), 0o600)
        json.dump(value, stream, sort_keys=True)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(staged, path)
    descriptor = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _check_cifs(source, root, uid, gid):
    for unit in (source / 'etc/systemd/system').glob('srv-plainnvr*.mount'):
        text = unit.read_text()
        if 'Type=cifs' not in text:
            continue
        incoming = root / unit.relative_to(source)
        if incoming.read_bytes() != unit.read_bytes():
            raise RuntimeError(f'CIFS mount changed in incoming slot: {unit.name}')
        options = next((line[8:] for line in text.splitlines()
                        if line.startswith('Options=')), '')
        tokens = options.split(',')
        if f'uid={uid}' not in tokens or f'gid={gid}' not in tokens or \
                'forceuid' not in tokens or 'forcegid' not in tokens:
            raise RuntimeError(f'CIFS identity does not match installed account: {unit.name}')


def reconcile(root, source=Path('/'), persistent=Path('/persist/nvr')):
    """Retain the booted slot's plainnvr IDs without changing its data or accounts."""
    root, source, persistent = map(Path, (root, source, persistent))
    active_passwd = _entries(source / 'etc/passwd')
    active_group = _entries(source / 'etc/group')
    uid = _number(active_passwd, 'plainnvr', 2)
    gid = _number(active_group, 'plainnvr', 2)
    if uid == 0 or gid == 0 or _number(active_passwd, 'plainnvr', 3) != gid:
        raise RuntimeError('Unsupported installed PlainNVR account identity')
    data = persistent.lstat()
    if not stat.S_ISDIR(data.st_mode) or (data.st_uid, data.st_gid) != (uid, gid):
        raise RuntimeError('Persistent data owner does not match installed PlainNVR account')
    _check_cifs(source, root, uid, gid)

    passwd, group = root / 'etc/passwd', root / 'etc/group'
    plan_path = root / PLAN
    if plan_path.exists():
        plan = json.loads(plan_path.read_text())
        if plan.get('schema') != 1 or (plan['target_uid'], plan['target_gid']) != (uid, gid):
            raise RuntimeError('Stale incoming-slot identity plan')
    else:
        users, groups = _entries(passwd), _entries(group)
        new_uid = _number(users, 'plainnvr', 2)
        new_gid = _number(groups, 'plainnvr', 2)
        if _number(users, 'plainnvr', 3) != new_gid:
            raise RuntimeError('Incoming PlainNVR primary group is inconsistent')
        if sum(int(row[2]) == new_uid for row in users.values()) != 1 or \
                sum(int(row[2]) == new_gid for row in groups.values()) != 1:
            raise RuntimeError('Incoming PlainNVR identity is shared with another account')
        uid_owners = [name for name, row in users.items() if int(row[2]) == uid]
        gid_owners = [name for name, row in groups.items() if int(row[2]) == gid]
        if len(uid_owners) > 1 or len(gid_owners) > 1:
            raise RuntimeError('Ambiguous incoming account collision')
        used_uids, used_gids = _owned_ids(root)
        used_uids.update(int(row[2]) for row in users.values())
        used_gids.update(int(row[2]) for row in groups.values())
        plan = {
            'schema': 1, 'target_uid': uid, 'target_gid': gid,
            'incoming_uid': new_uid, 'incoming_gid': new_gid,
            'uid_collision': uid_owners[0] if uid_owners and uid_owners[0] != 'plainnvr' else None,
            'gid_collision': gid_owners[0] if gid_owners and gid_owners[0] != 'plainnvr' else None,
            'relocated_uid': None, 'relocated_gid': None,
            'gid_members': [name for name, row in users.items()
                            if int(row[3]) == gid and name != 'plainnvr'],
        }
        if plan['uid_collision']:
            plan['relocated_uid'] = _free_id(used_uids)
        if plan['gid_collision']:
            plan['relocated_gid'] = _free_id(used_gids)
        if new_uid == uid and plan['uid_collision'] or new_gid == gid and plan['gid_collision']:
            raise RuntimeError('Incoming account database contains duplicate IDs')
        _save_plan(plan_path, plan)

    if plan['uid_collision']:
        name, relocated = plan['uid_collision'], plan['relocated_uid']
        if _number(_entries(passwd), name, 2) == uid:
            _move_ownership(root, 'uid', uid, relocated)
            _write_field(passwd, name, 2, uid, relocated)
        elif _number(_entries(passwd), name, 2) != relocated:
            raise RuntimeError('Unexpected UID collision state')
    if plan['gid_collision']:
        name, relocated = plan['gid_collision'], plan['relocated_gid']
        if _number(_entries(group), name, 2) == gid:
            _move_ownership(root, 'gid', gid, relocated)
            _write_field(group, name, 2, gid, relocated)
        elif _number(_entries(group), name, 2) != relocated:
            raise RuntimeError('Unexpected GID collision state')
        for member in plan['gid_members']:
            _write_field(passwd, member, 3, gid, relocated)

    if _number(_entries(passwd), 'plainnvr', 2) == plan['incoming_uid'] and \
            plan['incoming_uid'] != uid:
        _move_ownership(root, 'uid', plan['incoming_uid'], uid)
        _write_field(passwd, 'plainnvr', 2, plan['incoming_uid'], uid)
    if _number(_entries(group), 'plainnvr', 2) == plan['incoming_gid'] and \
            plan['incoming_gid'] != gid:
        _move_ownership(root, 'gid', plan['incoming_gid'], gid)
        _write_field(group, 'plainnvr', 2, plan['incoming_gid'], gid)
    _write_field(passwd, 'plainnvr', 3, plan['incoming_gid'], gid)
    if _number(_entries(passwd), 'plainnvr', 2) != uid or \
            _number(_entries(group), 'plainnvr', 2) != gid:
        raise RuntimeError('Incoming PlainNVR identity reconciliation failed')
    plan_path.unlink()
    os.sync()
    return {'uid': uid, 'gid': gid, 'uid_collision': plan['uid_collision'],
            'gid_collision': plan['gid_collision']}
