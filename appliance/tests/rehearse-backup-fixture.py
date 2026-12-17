"""Disposable rehearsal of the production backup copy/restore recipe."""
import hashlib
import os
import sqlite3
import stat
import subprocess
import tempfile
from pathlib import Path


def manifest(root):
    result = {}
    for path in sorted(root.rglob("*")):
        relative = str(path.relative_to(root))
        if path.is_file():
            result[relative] = (
                hashlib.sha256(path.read_bytes()).hexdigest(),
                stat.S_IMODE(path.stat().st_mode),
            )
    return result


with tempfile.TemporaryDirectory(prefix="plainnvr-backup-fixture-") as directory:
    root = Path(directory)
    source, backup, restored = (root / name for name in ("source", "backup", "restored"))
    data = source / "persist" / "nvr"
    recordings = source / "recordings" / "camera-fixture"
    config = source / "etc" / "plainnvr"
    for path in (data, recordings, config):
        path.mkdir(parents=True)
    database = data / "nvr.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE cameras (id TEXT PRIMARY KEY, name TEXT)")
        connection.execute("INSERT INTO cameras VALUES ('fixture', 'synthetic camera')")
    (recordings / "20261215T120000.mp4").write_bytes(b"synthetic recording fixture")
    (config / "runtime.env").write_text("NVR_DATA_DIR=/persist/nvr\n", encoding="utf-8")
    os.chmod(config / "runtime.env", 0o600)
    before = manifest(source)
    for destination in (backup, restored):
        destination.mkdir()
    subprocess.run(["rsync", "-aHAX", "--numeric-ids", "--one-file-system",
                    str(source) + "/", str(backup) + "/"], check=True)
    assert manifest(backup) == before, "backup checksum or mode mismatch"
    subprocess.run(["rsync", "-aHAX", "--numeric-ids", "--one-file-system",
                    str(backup) + "/", str(restored) + "/"], check=True)
    assert manifest(restored) == before, "restore checksum or mode mismatch"
    with sqlite3.connect(restored / "persist/nvr/nvr.sqlite3") as connection:
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("SELECT name FROM cameras WHERE id='fixture'").fetchone()[0] == "synthetic camera"
    print(f"PASS: {len(before)} files; checksums, modes, SQLite integrity and synthetic recording preserved")
