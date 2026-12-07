import hashlib
import json
import platform
import re
import sqlite3
import ssl
import sys
import zlib
from pathlib import Path

import pyexpat

REQUIRED_FIXES = {
    "CVE-2026-103995", "CVE-2026-116566", "CVE-2026-115506", "CVE-2026-113351",
    "CVE-2026-117610", "CVE-2026-118370", "CVE-2026-137992", "CVE-2026-141595",
    "CVE-2026-141596",
}


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


mode, image = sys.argv[1:]
review = json.loads(Path("/python-security-review.json").read_text())
if review["base_image"] != image:
    raise SystemExit("The Python security review identifies a different official base image.")
if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 14, 11):
    raise SystemExit("Expected CPython 3.14.11")
if pyexpat.version_info < (2, 11, 0):
    raise SystemExit("Expected Expat >= 2.11.0 in the actual CPython XML parser")
if not REQUIRED_FIXES <= review["fix_evidence"].keys() or any(
    not re.fullmatch(r"https://\S+", url) for url in review["fix_evidence"].values()
):
    raise SystemExit("Review the exact released runtime for every required CPython and Expat fix.")

# Report the actual process mapping on the official and final Linux images.
libraries = set()
for row in Path("/proc/self/maps").read_text().splitlines():
    path = row.split(maxsplit=5)[-1]
    if path.startswith("/") and Path(path).name.startswith("libexpat.so"):
        libraries.add(Path(path))
if len(libraries) > 1:
    raise SystemExit("Multiple system Expat libraries are loaded.")
identity = {
    "cpython_sha256": checksum(Path(sys.executable)),
    "pyexpat_sha256": checksum(Path(pyexpat.__file__)),
    "expat": ".".join(str(part) for part in pyexpat.version_info),
    "loaded_libexpat_sha256": checksum(next(iter(libraries))) if libraries else None,
}
if identity != review[mode]:
    raise SystemExit(f"Python runtime hashes or Expat linkage differ from the reviewed {mode} identity.")
print(f"CPython {platform.python_version()}, Expat {pyexpat.EXPAT_VERSION}")
print(json.dumps(identity, sort_keys=True))
print(f"{ssl.OPENSSL_VERSION}, SQLite {sqlite3.sqlite_version}, zlib {zlib.ZLIB_RUNTIME_VERSION}")