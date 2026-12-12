import hashlib
import http.client
import json
import platform
import re
import sqlite3
import ssl
import sys
import zlib
from pathlib import Path

import pyexpat

REQUIRED_ADVISORIES = {
    "CVE-2026-114583", "CVE-2026-115557",
    "CVE-2026-103995", "CVE-2026-116566", "CVE-2026-115506", "CVE-2026-113351",
    "CVE-2026-117610", "CVE-2026-118370", "CVE-2026-137951", "CVE-2026-137992",
    "CVE-2026-139881", "CVE-2026-141595", "CVE-2026-141596",
    "CVE-2026-147483",
}


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_expat(mode, provider, version, features, linked_hash):
    if mode not in {"base", "candidate"}:
        raise SystemExit("Select the base or candidate runtime.")
    if provider not in {"official", "patched-system"}:
        raise SystemExit("Select the reviewed Expat source for the candidate image.")

    # Expat lists flag features only when enabled. Their reported value is zero.
    xml_ge = "XML_GE" in features
    xml_unicode = "XML_UNICODE" in features
    xml_char_bytes = features.get("sizeof(XML_Char)")
    if xml_char_bytes not in {1, 2, 4} or xml_unicode != (xml_char_bytes > 1):
        raise SystemExit("The actual Expat build did not report consistent XML character settings.")

    if mode == "candidate" or provider == "official":
        if version < (2, 11, 0):
            raise SystemExit("Expected Expat >= 2.11.0 in the qualified CPython XML parser.")
        if (2, 6, 0) <= version <= (2, 11, 0) and not xml_ge and xml_unicode:
            raise SystemExit("The qualified Expat parser uses the build settings affected by CVE-2026-137951.")
    if mode == "candidate" and provider == "patched-system" and linked_hash is None:
        raise SystemExit("The candidate Python parser must load the reviewed patched system Expat library.")
    return {"xml_ge": xml_ge, "xml_unicode": xml_unicode, "xml_char_bytes": xml_char_bytes}


def runtime_identity(mode, provider):
    if sys.implementation.name != "cpython" or sys.version_info != (3, 14, 11, "final", 0):
        raise SystemExit("Expected CPython 3.14.11.")

    mapped_files = {
        Path(path)
        for row in Path("/proc/self/maps").read_text().splitlines()
        if (path := row.split(maxsplit=5)[-1]).startswith("/")
    }

    def loaded_library(prefix):
        libraries = {path for path in mapped_files if path.name.startswith(prefix)}
        if len(libraries) > 1:
            raise SystemExit(f"Multiple {prefix} libraries are loaded.")
        return next(iter(libraries)) if libraries else None

    libpython = loaded_library("libpython3.14.so")
    libexpat = loaded_library("libexpat.so")
    libexpat_hash = checksum(libexpat) if libexpat else None
    expat_settings = verify_expat(
        mode, provider, pyexpat.version_info, dict(pyexpat.features), libexpat_hash
    )
    if mode == "candidate" and provider == "patched-system":
        if libexpat.parent != Path("/usr/local/lib/plainnvr-expat"):
            raise SystemExit("pyexpat did not map the library from the patched Expat build.")
        import _elementtree

        parser = _elementtree.XMLParser()
        parser.feed(b"<fixture>normal XML</fixture>")
        if parser.close().text != "normal XML":
            raise SystemExit("The CPython XML accelerator did not parse normal XML.")
    return {
        "cpython_sha256": checksum(Path(sys.executable)),
        "http_client_sha256": checksum(Path(http.client.__file__)),
        "loaded_libpython_sha256": checksum(libpython) if libpython else None,
        "pyexpat_sha256": checksum(Path(pyexpat.__file__)),
        "expat": ".".join(str(part) for part in pyexpat.version_info),
        "loaded_libexpat": str(libexpat) if libexpat else None,
        "loaded_libexpat_sha256": libexpat_hash,
        "expat_build": expat_settings,
    }


def main():
    mode, image = sys.argv[1:]
    review = json.loads(Path("/python-security-review.json").read_text())
    if review["base_image"] != image:
        raise SystemExit("The Python security review identifies a different official base image.")
    if not REQUIRED_ADVISORIES <= review["fix_evidence"].keys() or any(
        not re.fullmatch(r"https://\S+", url) for url in review["fix_evidence"].values()
    ):
        raise SystemExit("Review the exact released runtime for every required CPython and Expat advisory.")
    identity = runtime_identity(mode, review["expat_provider"])
    if identity != review[mode]:
        raise SystemExit(f"Python runtime hashes, Expat linkage, or build settings differ from the reviewed {mode} identity.")
    print(f"CPython {platform.python_version()}, Expat {pyexpat.EXPAT_VERSION}")
    print(json.dumps(identity, sort_keys=True))
    print(f"{ssl.OPENSSL_VERSION}, SQLite {sqlite3.sqlite_version}, zlib {zlib.ZLIB_RUNTIME_VERSION}")


if __name__ == "__main__":
    main()
