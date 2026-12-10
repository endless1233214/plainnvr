"""Inventory the CPython runtime from within the monitored Alpine image."""
import _bz2  # Load the native bzip2 provider for the linkage inventory.
import _lzma  # Load the native xz provider for the linkage inventory.
import hashlib
from importlib.util import find_spec
import json
from pathlib import Path
import re
import sqlite3
import ssl
import sys
import zlib
import pyexpat


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


apk_db = Path("/lib/apk/db/installed").read_text()
apk = {}
for record in apk_db.split("\n\n"):
    fields = dict(line.split(":", 1) for line in record.splitlines() if re.match(r"^[PV]:", line))
    if "P" in fields and "V" in fields:
        apk[fields["P"]] = fields["V"]
mapped = {line.split()[-1] for line in Path("/proc/self/maps").read_text().splitlines() if "/" in line}
system_libraries = {
    "libssl3": "libssl.so.", "libcrypto3": "libcrypto.so.", "sqlite-libs": "libsqlite3.so.",
    "libbz2": "libbz2.so.", "xz-libs": "liblzma.so.", "zlib": "libz.so.",
}
if any(not any(Path(name).name.startswith(prefix) for name in mapped) for prefix in system_libraries.values()):
    raise SystemExit("An expected CPython system library linkage is missing")
if any(Path(name).name.startswith("libexpat.so.") for name in mapped):
    raise SystemExit("CPython Expat linkage changed. Review the package provider.")

print(json.dumps({
    "implementation": sys.implementation.name,
    "cpython": ".".join(map(str, sys.version_info[:3])),
    "pip_installed": find_spec("pip") is not None,
    "expat": pyexpat.EXPAT_VERSION.removeprefix("expat_"),
    "binary_sha256": sha256(sys.executable),
    "expat_module_sha256": sha256(pyexpat.__file__),
    "openssl": ssl.OPENSSL_VERSION,
    "sqlite": sqlite3.sqlite_version,
    "zlib": zlib.ZLIB_RUNTIME_VERSION,
    "system_apk": {name: apk[name] for name in system_libraries},
}, indent=2))
