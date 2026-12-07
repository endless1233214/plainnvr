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
    "CVE-2026-114583", "CVE-2026-115557",
    "CVE-2026-103995", "CVE-2026-116566", "CVE-2026-115506", "CVE-2026-113351",
    "CVE-2026-117610", "CVE-2026-118370", "CVE-2026-137992", "CVE-2026-139881", "CVE-2026-141595",
    "CVE-2026-141596",
}


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


mode, image = sys.argv[1:]
review = json.loads(Path("/python-security-review.json").read_text())
if review["base_image"] != image:
    raise SystemExit("The Python security review identifies a different official base image.")
if sys.implementation.name != "cpython" or sys.version_info != (3, 14, 11, "final", 0):
    raise SystemExit("Expected CPython 3.14.11")
provider = review["expat_provider"]
if provider not in {"official", "patched-system"}:
    raise SystemExit("Select the reviewed Expat source for the final image.")
if (mode == "final" or provider == "official") and pyexpat.version_info < (2, 11, 0):
    raise SystemExit("Expected Expat >= 2.11.0 in the qualified CPython XML parser")
if not REQUIRED_FIXES <= review["fix_evidence"].keys() or any(
    not re.fullmatch(r"https://\S+", url) for url in review["fix_evidence"].values()
):
    raise SystemExit("Review the exact released runtime for every required CPython and Expat fix.")

# Report the actual process mapping on the official and final Linux images.
mapped_files = {
    Path(path)
    for row in Path("/proc/self/maps").read_text().splitlines()
    if (path := row.split(maxsplit=5)[-1]).startswith("/")
}


def loaded_library_hash(prefix):
    libraries = {path for path in mapped_files if path.name.startswith(prefix)}
    if len(libraries) > 1:
        raise SystemExit(f"Multiple {prefix} libraries are loaded.")
    return checksum(next(iter(libraries))) if libraries else None


libexpat_hash = loaded_library_hash("libexpat.so")
if mode == "final" and provider == "patched-system" and libexpat_hash is None:
    raise SystemExit("The final Python parser must load the reviewed patched system Expat library.")

identity = {
    "cpython_sha256": checksum(Path(sys.executable)),
    "loaded_libpython_sha256": loaded_library_hash("libpython3.14.so"),
    "pyexpat_sha256": checksum(Path(pyexpat.__file__)),
    "expat": ".".join(str(part) for part in pyexpat.version_info),
    "loaded_libexpat_sha256": libexpat_hash,
}
if identity != review[mode]:
    raise SystemExit(f"Python runtime hashes or Expat linkage differ from the reviewed {mode} identity.")
print(f"CPython {platform.python_version()}, Expat {pyexpat.EXPAT_VERSION}")
print(json.dumps(identity, sort_keys=True))
print(f"{ssl.OPENSSL_VERSION}, SQLite {sqlite3.sqlite_version}, zlib {zlib.ZLIB_RUNTIME_VERSION}")