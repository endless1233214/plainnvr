#!/usr/bin/env python3
"""Verify frozen local OS bytes before importing them to the Actions artifact gate."""

import argparse
import hashlib
from pathlib import Path
import re
import subprocess


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(stream):
    hasher = hashlib.sha256()
    while chunk := stream.read(1024 * 1024):
        hasher.update(chunk)
    return hasher.hexdigest()


def git_archive_digest(source):
    # The source revision selects one export format. Never retry a failed
    # digest with another conversion or infer it from a supplied filename.
    revision = subprocess.check_output(
        ["git", "show", f"{source}:appliance/installer/REVISION"]
    ).strip()
    require(re.fullmatch(rb"[1-9][0-9]*", revision), "Invalid source installer revision")
    config = ["-c", "core.autocrlf=true"]  # frozen Windows exports through revision 24
    if int(revision) >= 25:
        config = ["-c", "core.autocrlf=false", "-c", "core.eol=lf"]
    process = subprocess.Popen(["git", *config, "archive", "--format=tar", source], stdout=subprocess.PIPE)
    try:
        result = digest(process.stdout)
    finally:
        process.stdout.close()
    require(process.wait() == 0, "Frozen source commit is unavailable")
    return result


def verify(args):
    require(re.fullmatch(r"[0-9a-f]{40}", args.source), "Invalid source commit")
    iso_name = re.fullmatch(r"plainnvr-os-[0-9]+\.[0-9]+\.[0-9]+-installer[1-9][0-9]*-amd64\.hybrid\.iso", args.iso_name)
    bundle_name = re.fullmatch(r"plainnvr-os-[0-9]+\.[0-9]+\.[0-9]+-amd64\.CI-TEST\.raucb", args.bundle_name)
    require(iso_name and bundle_name, "Invalid candidate artifact name")
    for value in (args.iso_sha256, args.bundle_sha256, args.cert_sha256):
        require(re.fullmatch(r"[0-9a-f]{64}", value), "Invalid candidate digest")
    files = (
        ("source.tar", args.source_tar, git_archive_digest(args.source), 512 * 1024 * 1024),
        ("ci-test-public.pem", args.test_cert, args.cert_sha256, 64 * 1024),
        (args.iso_name, args.iso, args.iso_sha256, 8 * 1024 * 1024 * 1024),
        (args.bundle_name, args.bundle, args.bundle_sha256, 8 * 1024 * 1024 * 1024),
    )
    for name, raw_path, expected, limit in files:
        path = Path(raw_path)
        require(path.name == name and path.is_file() and not path.is_symlink(), f"Missing candidate input: {name}")
        require(0 < path.stat().st_size <= limit, f"Invalid candidate size: {name}")
        with path.open("rb") as stream:
            require(digest(stream) == expected, f"Candidate input differs from approved bytes: {name}")
    print("Verified frozen source and each original candidate input.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "iso-name", "iso-sha256", "bundle-name", "bundle-sha256", "cert-sha256",
                 "source-tar", "test-cert", "iso", "bundle"):
        parser.add_argument(f"--{name}", required=True)
    verify(parser.parse_args())


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Candidate import rejected: {error}") from error
