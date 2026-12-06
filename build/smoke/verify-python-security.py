import hashlib
import platform
import sqlite3
import ssl
import sys
import zlib
from pathlib import Path
import pyexpat as expat

if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 14, 11):
    raise SystemExit("Expected CPython 3.14.11")
if expat.version_info < (2, 11, 0):
    raise SystemExit("Expected Expat >= 2.11.0 in the actual CPython XML parser")

for label, binary in (("Interpreter", Path(sys.executable)), ("pyexpat", Path(expat.__file__))):
    with binary.open("rb") as stream:
        print(f"{label} {binary} sha256:{hashlib.file_digest(stream, 'sha256').hexdigest()}")
print(f"CPython {platform.python_version()}, Expat {expat.EXPAT_VERSION}")
print(f"{ssl.OPENSSL_VERSION}, SQLite {sqlite3.sqlite_version}, zlib {zlib.ZLIB_RUNTIME_VERSION}")
