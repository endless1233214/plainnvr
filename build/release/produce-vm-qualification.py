#!/usr/bin/env python3
"""Run the disposable VM matrix over the verified archive and sign its outcome."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from vm_qualification import ASSERTIONS, NAMESPACE, identity, require, sha256, validate_report, verify_attestation


def member(archive, name):
    matches = [item for item in archive.infolist() if item.filename == name]
    require(len(matches) == 1 and matches[0].file_size > 0,
            f"Missing, empty or ambiguous archive member: {name}")
    return matches[0]


def extract_candidate(archive_path, folder, expected, revision):
    require(sha256(archive_path) == expected["archive_sha256"], "Qualification archive SHA-256 mismatch")
    version = expected["version"]
    installer = f"plainnvr-os-{version}-installer{revision}-amd64.hybrid.iso"
    suffix = ".CI-TEST" if expected["stage"] == "sign" else ""
    bundle = f"plainnvr-os-{version}-amd64{suffix}.raucb"
    with zipfile.ZipFile(archive_path) as archive:
        source = member(archive, "source-commit.txt")
        require(source.file_size <= 42 and archive.read(source).decode().strip() == expected["source_commit"],
                "Archive identifies different source revision")
        for name, digest in ((installer, expected["installer_sha256"]), (bundle, expected["bundle_sha256"])):
            path = folder / name
            with archive.open(member(archive, name)) as stream, path.open("xb") as output:
                shutil.copyfileobj(stream, output)
            require(sha256(path) == digest, f"Artifact digest mismatch: {name}")
            path.chmod(0o444)
        if expected["stage"] == "sign":
            certificate = member(archive, "ci-test-public.pem")
            require(certificate.file_size <= 65536, "Oversized test public certificate")
            (folder / certificate.filename).write_bytes(archive.read(certificate))
            (folder / certificate.filename).chmod(0o444)
    return folder / installer, folder / bundle


def read_case_log(data, case):
    required = ASSERTIONS[case]
    # Checkpoint lines come from assertions in the commissioned harness.
    lines = data.splitlines()
    markers = [line[6:].decode("ascii") for line in lines if line.startswith(b"CHECK ")]
    require(len(markers) == len(required) and set(markers) == required,
            f"{case} is missing, repeating or adding required checkpoints")
    require(any(line.strip() and not line.startswith(b"CHECK ") for line in lines),
            f"{case} has no underlying VM observations")
    return {"result": "pass", "evidence_sha256": hashlib.sha256(data).hexdigest(), "assertions": sorted(required)}


def run_matrix(arguments):
    expected = identity({
        "STAGE": arguments.stage, "VERSION": arguments.version, "SOURCE": arguments.source_commit,
        "ARTIFACT_ID": arguments.artifact_id, "ARCHIVE_SHA256": arguments.archive_sha256,
        "ISO_SHA256": arguments.installer_sha256, "BUNDLE_SHA256": arguments.bundle_sha256,
    })
    require(re.fullmatch(r"[1-9][0-9]*", arguments.revision), "Invalid installer revision")
    output = arguments.output.resolve()
    matrix = arguments.matrix.resolve(strict=True)
    matrix_digest = sha256(matrix)
    require(os.access(matrix, os.X_OK), "The commissioned VM dispatcher must be executable")
    output.mkdir(mode=0o700)
    logs = output / "logs"
    logs.mkdir(mode=0o700)
    results = {}
    with TemporaryDirectory(prefix="plainnvr-verified-vm-inputs-") as scratch:
        folder = Path(scratch)
        iso, bundle = extract_candidate(arguments.archive, folder, expected, arguments.revision)
        case_env = dict(os.environ, PLAINNVR_VM_STAGE=arguments.stage, PLAINNVR_VM_SOURCE=arguments.source_commit,
                        PLAINNVR_VM_VERSION=arguments.version, PLAINNVR_VM_REVISION=arguments.revision,
                        PLAINNVR_VM_ISO=str(iso), PLAINNVR_VM_BUNDLE=str(bundle),
                        PLAINNVR_VM_ISO_SHA256=arguments.installer_sha256,
                        PLAINNVR_VM_BUNDLE_SHA256=arguments.bundle_sha256)
        for name in ("GH_TOKEN", "GITHUB_TOKEN", "SSH_AUTH_SOCK", "PLAINNVR_VM_TEST_CERT"):
            case_env.pop(name, None)
        if arguments.stage == "sign":
            case_env["PLAINNVR_VM_TEST_CERT"] = str(folder / "ci-test-public.pem")
        for case in ("signature-payload", *(case for case in ASSERTIONS if case != "signature-payload")):
            path = logs / f"{case}.log"
            with path.open("xb") as stream:
                outcome = subprocess.run([str(matrix), case], env=case_env, stdout=stream, stderr=subprocess.STDOUT)
            require(outcome.returncode == 0, f"VM case {case} failed ({outcome.returncode}); retained {path}")
            results[case] = read_case_log(path.read_bytes(), case)
            print(f"Captured {case}: sha256:{results[case]['evidence_sha256']}", flush=True)
        require(sha256(iso) == expected["installer_sha256"] and sha256(bundle) == expected["bundle_sha256"],
                "A candidate artifact changed while the matrix ran")
        require(sha256(matrix) == matrix_digest, "Commissioned VM dispatcher changed while the matrix ran")

    archive_path = output / "private-vm-evidence.zip"
    with zipfile.ZipFile(archive_path, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(logs.iterdir()):
            archive.write(path, path.name)
    report = dict(expected, private_evidence_archive_sha256=sha256(archive_path), matrix_sha256=matrix_digest,
                  tests=results)
    validate_report(report, expected)
    manifest = output / "vm-manifest.json"
    manifest.write_bytes((json.dumps(report, indent=2, sort_keys=True) + "\n").encode())
    subprocess.run(["ssh-keygen", "-Y", "sign", "-f", str(arguments.evidence_key.resolve(strict=True)),
                    "-n", NAMESPACE, str(manifest)], check=True)


def verify_private(arguments):
    folder = arguments.output
    data = (folder / "vm-manifest.json").read_bytes()
    signature = (folder / "vm-manifest.json.sig").read_bytes()
    report = verify_attestation(data, signature, {}, arguments.signers)
    archive_path = folder / "private-vm-evidence.zip"
    require(sha256(archive_path) == report["private_evidence_archive_sha256"], "Private VM archive digest mismatch")
    with zipfile.ZipFile(archive_path) as archive:
        for case, expected in report["tests"].items():
            log = archive.read(member(archive, f"{case}.log"))
            require(read_case_log(log, case) == expected, f"Private VM log digest mismatch: {case}")
    print("Verified private VM archive and each signed case log.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    runner = commands.add_parser("run", help="Execute the isolated qualification and sign successful evidence.")
    for name in ("stage", "version", "revision", "source-commit", "artifact-id", "archive-sha256", "installer-sha256",
                 "bundle-sha256"):
        runner.add_argument(f"--{name}", required=True)
    for name in ("output", "archive", "matrix", "evidence-key"):
        runner.add_argument(f"--{name}", type=Path, required=True)
    verification = commands.add_parser("verify-private", help="Rehash preserved case logs with the signed manifest.")
    verification.add_argument("--output", type=Path, required=True)
    verification.add_argument("--signers", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "run":
        run_matrix(args)
    else:
        verify_private(args)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError, zipfile.BadZipFile) as error:
        sys.exit(f"VM evidence rejected: {error}")
