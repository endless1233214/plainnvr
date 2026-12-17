#!/usr/bin/env python3
"""Verify the DSA-6690-1 package and its OpenSSL dependency on built media."""
import gzip
import hashlib
import subprocess
import sys
from pathlib import Path


def paragraphs(text):
    for paragraph in text.split("\n\n"):
        yield dict(line.split(": ", 1) for line in paragraph.splitlines()
                   if not line.startswith((" ", "\t")) and ": " in line)


def version_floor(records, name, minimum, location):
    for record in records:
        if record.get("Package") != name:
            continue
        if "Status" in record and not record["Status"].endswith(("installed", "unpacked")):
            continue
        version = record["Version"]
        if subprocess.run(["dpkg", "--compare-versions", version, "lt", minimum]).returncode == 0:
            raise SystemExit(f"{location}: {name} {version} is below {minimum}")
        print(f"{location}: {name} {version}")
        return version
    print(f"{location}: {name} absent")
    return None


def checksum(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def check_initrd(profile, path, packages):
    status = list(paragraphs(path.read_text()))
    wpa_version, _ = packages["wpasupplicant-udeb"]
    wpa = version_floor(status, "wpasupplicant-udeb", wpa_version, f"{profile} initrd")
    if wpa and wpa != wpa_version:
        raise SystemExit(f"{profile} initrd: wpasupplicant-udeb differs from its offline pin")
    for name in ("libcrypto3-udeb", "libssl3-udeb"):
        expected, _ = packages[name]
        if version_floor(status, name, expected, f"{profile} initrd") != expected:
            raise SystemExit(f"{profile} initrd: {name} differs from its offline pin")


def main():
    lock = Path(__file__).with_name("wifi-security.lock")
    packages = {name: (version, digest)
                for name, version, _, digest in (line.split() for line in lock.read_text().splitlines())}
    if sys.argv[1] == "initrd":
        profile, status = sys.argv[2:]
        check_initrd(profile, Path(status), packages)
        return

    media, inventory = map(Path, sys.argv[1:])
    index = media / "dists/trixie/main/debian-installer/binary-amd64/Packages"
    index_bytes = index.read_bytes()
    if gzip.decompress(index.with_suffix(".gz").read_bytes()) != index_bytes:
        raise SystemExit("Offline installer package indices differ")
    records = list(paragraphs(index_bytes.decode()))
    # Require the exact offline copies even for packages absent from an initrd.
    extra = {"libc6-udeb", "libdbus-1-3-udeb", "dbus-udeb", "libzstd1-udeb"}
    security = lock.with_name("security-packages.lock")
    pins = {name: (version, digest)
            for name, version, kind, digest in (line.split() for line in security.read_text().splitlines())
            if name in extra and kind == "udeb"}
    if pins.keys() != extra:
        raise SystemExit("Missing installer security pins")
    for name, (version, digest) in {**packages, **pins}.items():
        matches = [record for record in records if record.get("Package") == name]
        copies = list(media.rglob(f"{name}_*.udeb"))
        if len(matches) != 1 or len(copies) != 1:
            raise SystemExit(f"Expected exactly one offline index entry and media copy for {name}")
        (record,) = matches
        (package,) = copies
        if (record.get("Version"), record.get("Architecture"), record.get("SHA256"),
                record.get("Filename"), record.get("Size")) != (
                version, "amd64", digest, package.relative_to(media).as_posix(), str(package.stat().st_size)):
            raise SystemExit(f"Offline installer index selects the wrong {name} package")
        if checksum(package) != digest:
            raise SystemExit(f"Offline installer bytes differ for {name}")
        for field, expected in (("Package", name), ("Version", version), ("Architecture", "amd64")):
            actual = subprocess.check_output(["dpkg-deb", "-f", package, field], text=True).strip()
            if actual != expected:
                raise SystemExit(f"Offline {name} has unexpected {field}: {actual}")
        print(f"offline: {name} {version} {digest}")

    for profile in ("text", "gtk"):
        check_initrd(profile, inventory / f"{profile}-installer.status", packages)

    version_floor(paragraphs((inventory / "status").read_text()), "wpasupplicant", packages["wpasupplicant-udeb"][0], "live root")
    for package in media.rglob("wpasupplicant_*.deb"):
        version = subprocess.check_output(["dpkg-deb", "-f", package, "Version"], text=True).strip()
        version_floor([{"Package": "wpasupplicant", "Version": version}], "wpasupplicant", packages["wpasupplicant-udeb"][0], "offline runtime pool")


if __name__ == "__main__":
    main()
