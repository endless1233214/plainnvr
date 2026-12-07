#!/usr/bin/env python3
"""Validate exact-artifact evidence from the isolated trusted VM host."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from vm_qualification import CASES, SIGNATURE_STEPS, SOURCE_STEP, identity, require, validate_report, verify_attestation

MANIFEST = Path("vm-manifest.json")
SIGNATURE = Path("vm-manifest.json.sig")


def main():
    env = os.environ
    mode, *args = sys.argv[1:]
    if mode == "verify":
        data = env["VM_MANIFEST"].encode()
        signature = env["VM_SIGNATURE"].encode()
        verify_attestation(data, signature, identity(env))
        MANIFEST.write_bytes(data)
        SIGNATURE.write_bytes(signature)
    elif mode == "check":
        case, = args
        report = validate_report(json.loads(MANIFEST.read_bytes()), identity(env))
        print(f"Verified signed VM evidence for {case}: sha256:{report['tests'][case]['evidence_sha256']}")
    elif mode == "receipt":
        expected = identity(env)
        data = MANIFEST.read_bytes()
        report = verify_attestation(data, SIGNATURE.read_bytes(), expected)
        receipt = dict(expected, result="pass", run_id=int(env["GITHUB_RUN_ID"]),
                       run_attempt=int(env["GITHUB_RUN_ATTEMPT"]),
                       vm_manifest_sha256=hashlib.sha256(data).hexdigest(),
                       private_evidence_archive_sha256=report["private_evidence_archive_sha256"],
                       tests=dict.fromkeys([SOURCE_STEP, *CASES, SIGNATURE_STEPS[report["stage"]]], "pass"))
        Path("qualification.json").write_text(json.dumps(receipt), encoding="utf-8")
    else:
        raise ValueError("Choose verify, check or receipt")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"VM qualification rejected: {error}") from error
