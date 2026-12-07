#!/usr/bin/env python3
"""Validate exact-artifact evidence from the isolated trusted VM host."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CASES = {
    "Clean UEFI install and first boot": "clean-uefi",
    "Live view, recording and playback": "media",
    "Upgrade and healthy boot": "healthy-upgrade",
    "Manual rollback": "manual-rollback",
    "Failed trial fallback": "failed-trial-fallback",
    "Interrupted update recovery": "interrupted-update",
    "Camera, database and recording preservation": "preservation",
}
SIGNATURE_STEPS = {
    "sign": "Verify the test-key signature and payload",
    "publish": "Verify the official signature and qualified payload",
}
SOURCE_STEP = "Verify tested source and artifacts"
NAMESPACE = "plainnvr-os-vm-qualification"
SIGNER = "plainnvr-os-vm"
MANIFEST = Path("validated-vm-manifest.json")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(env):
    return {
        "stage": env["STAGE"],
        "version": env["VERSION"],
        "source_commit": env["SOURCE"],
        "artifact_id": int(env["ARTIFACT_ID"]),
        "archive_sha256": env["ARCHIVE_SHA256"],
        "installer_sha256": env["ISO_SHA256"],
        "bundle_sha256": env["BUNDLE_SHA256"],
    }


def verify_attestation(data, signature, expected, signers):
    require(len(data) <= 16384 and len(signature) <= 4096, "Oversized VM evidence")
    require(signers.is_file(), "The protected branch does not have a reviewed VM evidence key")
    path = MANIFEST.with_suffix(".sig")
    path.write_bytes(signature)
    try:
        subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(signers),
                        "-I", SIGNER, "-n", NAMESPACE, "-s", str(path)],
                       input=data, check=True)
    finally:
        path.unlink()
    report = json.loads(data)
    require(all(report.get(key) == value for key, value in expected.items()),
            "VM evidence identifies different artifacts or stage")
    require(re.fullmatch(r"[0-9a-f]{64}", report["private_evidence_archive_sha256"]),
            "Missing private VM evidence archive digest")
    tests = report["tests"]
    require(tests.keys() == set(CASES.values()) | {"signature-payload"},
            "VM evidence is missing a required case")
    hashes = set()
    for case, row in tests.items():
        require(row.get("result") == "pass" and re.fullmatch(r"[0-9a-f]{64}", row["evidence_sha256"]),
                f"VM case {case} lacks passing evidence")
        require(row["evidence_sha256"] not in hashes, "VM test evidence must be distinct")
        hashes.add(row["evidence_sha256"])
    return report


def main():
    env = os.environ
    mode, *args = sys.argv[1:]
    if mode == "verify":
        report = verify_attestation(env["VM_MANIFEST"].encode(), env["VM_SIGNATURE"].encode(),
                                    identity(env), Path("build/release/os-vm-allowed-signers"))
        MANIFEST.write_text(json.dumps(report), encoding="utf-8")
    elif mode == "check":
        case, = args
        row = json.loads(MANIFEST.read_text(encoding="utf-8"))["tests"][case]
        require(row["result"] == "pass", f"VM case {case} did not pass")
        print(f"Verified signed VM evidence for {case}: sha256:{row['evidence_sha256']}")
    elif mode == "receipt":
        report = identity(env)
        report.update(result="pass", run_id=int(env["GITHUB_RUN_ID"]),
                      run_attempt=int(env["GITHUB_RUN_ATTEMPT"]),
                      tests=dict.fromkeys([SOURCE_STEP, *CASES, SIGNATURE_STEPS[report["stage"]]], "pass"))
        Path("qualification.json").write_text(json.dumps(report), encoding="utf-8")
    else:
        raise ValueError("Choose verify, check or receipt")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"VM qualification rejected: {error}") from error
