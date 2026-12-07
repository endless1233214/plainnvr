"""Shared input and signed evidence contract for the isolated OS VM host."""
import hashlib
import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

CASES = {
    "Clean UEFI install and first boot": "clean-uefi",
    "Verify offline packages and kernel ABI": "offline-packages",
    "Verify Cage, Xwayland and graphical installer": "graphics",
    "Verify optional SSH, SFTP and network console": "ssh",
    "Verify ONVIF discovery and camera controls": "onvif",
    "Live view, recording and playback": "media",
    "Upgrade and healthy boot": "healthy-upgrade",
    "Manual rollback": "manual-rollback",
    "Failed trial fallback": "failed-trial-fallback",
    "Interrupted update recovery": "interrupted-update",
    "Camera, database and recording preservation": "preservation",
    "Verify exact-artifact security inventory": "security-inventory",
}
ASSERTIONS = {
    "clean-uefi": {"uefi", "clean-install", "first-boot"},
    "offline-packages": {"offline-install", "matching-kernel-abi", "package-inventories"},
    "graphics": {"cage", "xwayland", "graphical-installer"},
    "ssh": {"ssh-key-only", "sftp", "installer-network-console"},
    "onvif": {"discovery", "camera-controls"},
    "media": {"webrtc", "rtsp", "recording", "playback", "seeking", "reconnect"},
    "healthy-upgrade": {"test-baseline-0.2.3", "update", "healthy"},
    "manual-rollback": {"manual-rollback", "baseline-healthy"},
    "failed-trial-fallback": {"failed-trial", "automatic-fallback"},
    "interrupted-update": {"recovery-before-reboot", "recovery-during-write"},
    "preservation": {"camera-configuration", "database-integrity", "recordings"},
    "security-inventory": {"live-squashfs", "installed-root", "installer-initrds", "rauc-payload"},
    "signature-payload": {"bundle-signature", "rootfs-payload", "established-trust-root"},
}
SIGNATURE_STEPS = {
    "sign": "Verify the test-key signature and payload",
    "publish": "Verify the official signature and qualified payload",
}
SOURCE_STEP = "Verify tested source and artifacts"
NAMESPACE = "plainnvr-os-vm-qualification"
SIGNER = "plainnvr-os-vm"
SIGNERS_PATH = Path("build/release/os-vm-allowed-signers")
DIGEST = r"[0-9a-f]{64}"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def identity(env):
    values = {
        "stage": env["STAGE"], "version": env["VERSION"], "source_commit": env["SOURCE"],
        "artifact_id": int(env["ARTIFACT_ID"]), "archive_sha256": env["ARCHIVE_SHA256"],
        "installer_sha256": env["ISO_SHA256"], "bundle_sha256": env["BUNDLE_SHA256"],
    }
    require(values["stage"] in SIGNATURE_STEPS, "Invalid qualification stage")
    require(re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", values["version"]),
            "Invalid OS version")
    require(re.fullmatch(r"[0-9a-f]{40}", values["source_commit"]) and values["artifact_id"] > 0,
            "Invalid source commit or artifact ID")
    for name in ("archive_sha256", "installer_sha256", "bundle_sha256"):
        require(re.fullmatch(DIGEST, values[name]), f"Invalid {name}")
    return values


def validate_report(report, expected):
    require(all(report.get(key) == value for key, value in expected.items()),
            "VM evidence identifies different artifacts or stage")
    for name in ("private_evidence_archive_sha256", "matrix_sha256"):
        require(re.fullmatch(DIGEST, report[name]), f"Missing {name}")
    tests = report["tests"]
    require(tests.keys() == ASSERTIONS.keys(), "VM evidence is missing a required case")
    hashes = set()
    for case, row in tests.items():
        require(row.get("result") == "pass" and re.fullmatch(DIGEST, row["evidence_sha256"])
                and row.get("assertions") == sorted(ASSERTIONS[case]),
                f"VM case {case} lacks passing evidence")
        require(row["evidence_sha256"] not in hashes, "VM test evidence must be distinct")
        hashes.add(row["evidence_sha256"])
    return report


def verify_attestation(data, signature, expected, signers=SIGNERS_PATH):
    require(len(data) <= 16384 and len(signature) <= 4096, "Oversized VM evidence")
    require(signers.is_file() and not signers.is_symlink(),
            "The protected branch does not have a reviewed VM evidence key")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "manifest.sig"
        path.write_bytes(signature)
        subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(signers),
                        "-I", SIGNER, "-n", NAMESPACE, "-s", str(path)],
                       input=data, check=True)
    return validate_report(json.loads(data), expected)
