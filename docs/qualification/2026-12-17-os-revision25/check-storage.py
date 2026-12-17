"""Run against the extracted revision 25 storage.py in a disposable Linux directory."""
import hashlib
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

source = Path(sys.argv[1])
assert hashlib.sha256(source.read_bytes()).hexdigest() == "680f262b9a31a870ffacd6018f9215f2c1838b458ab5320d4c0647c27086754d"
spec = importlib.util.spec_from_file_location("storage", source)
storage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(storage)


def rejected(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("Expected rejection")


def check(root):
    for name in ("", "/", "..", ".", "a//b", "a/../b", "/tmp", "a\\b", "\n", "a" * 161):
        with patch.object(os, "open", side_effect=AssertionError("unexpected filesystem access")):
            rejected(lambda: storage.empty_directory(root, name))
    outside = root / "other"
    outside.mkdir()
    outside.chmod(0o750)
    (root / "link").symlink_to(outside)
    rejected(lambda: storage.empty_directory(root, "link/child"))
    rejected(lambda: storage.storage_directory(root, "link"))
    original = os.mkdir

    def replace_created(name, mode, *, dir_fd):
        original(name, mode, dir_fd=dir_fd)
        os.rename(root / name, root / "displaced")
        (root / name).symlink_to(outside)

    with patch.object(os, "mkdir", side_effect=replace_created):
        rejected(lambda: storage.empty_directory(root, "fresh"))
    assert not list(outside.iterdir()) and outside.stat().st_mode & 0o777 == 0o750
    leaf = storage.empty_directory(root, "valid/nested")
    assert storage.storage_directory(root, "valid/nested") == leaf
    (leaf / "keep").write_text("fixture")
    rejected(lambda: storage.empty_directory(root, "valid/nested"))
    assert (leaf / "keep").read_text() == "fixture"
    print("PASS invalid components, linked parent and leaf, replacement before reopen, nested retry and preservation")


if __name__ == "__main__":
    account = SimpleNamespace(pw_uid=os.geteuid(), pw_gid=os.getegid())
    with tempfile.TemporaryDirectory() as tmp, patch.object(storage.pwd, "getpwnam", return_value=account):
        check(Path(tmp))
