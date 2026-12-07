"""Disposable-key fixtures for the OS qualification evidence producer and its private archive."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from argparse import Namespace
from pathlib import Path

from vm_qualification import ASSERTIONS, SIGNER, sha256

PRODUCER = Path(__file__).with_name("produce-vm-qualification.py")
spec = importlib.util.spec_from_file_location("vm_producer", PRODUCER)
producer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(producer)


class TrustedProducerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="plainnvr-disposable-host-fixture-")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        archive = self.root / "fixture.zip"
        self.source = "a" * 40
        iso_name = "plainnvr-os-0.2.4-installer17-amd64.hybrid.iso"
        bundle_name = "plainnvr-os-0.2.4-amd64.CI-TEST.raucb"
        iso, bundle = (self.root / name for name in (iso_name, bundle_name))
        iso.write_text("Disposable ISO fixture\n")
        bundle.write_text("Disposable RAUC fixture\n")
        with zipfile.ZipFile(archive, "w") as output:
            output.writestr("source-commit.txt", self.source + "\n")
            output.writestr("ci-test-public.pem", "DISPOSABLE CERTIFICATE FIXTURE\n")
            output.write(iso, iso_name)
            output.write(bundle, bundle_name)
        self.key = self.root / "disposable-fixture-key"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(self.key)], check=True)
        self.signers = self.root / "fixture-allowed-signers"
        public = self.key.with_suffix(".pub").read_text().strip()
        self.signers.write_text(f"{SIGNER} {public}\n")
        self.args = Namespace(stage="sign", version="0.2.4", revision="17", source_commit=self.source,
                              artifact_id="71", archive_sha256=sha256(archive), installer_sha256=sha256(iso),
                              bundle_sha256=sha256(bundle), archive=archive, output=self.root / "results",
                              matrix=self.root / "fixture-matrix", evidence_key=self.key, signers=self.signers)

    def write_matrix(self, failure_case="", omit_checkpoint=False):
        # This test-only dispatcher produces disposable fixture logs. Its key
        # is generated in a temporary directory and is never enrolled.
        self.args.matrix.write_text(
            f"#!{sys.executable}\n"
            "import os, sys\n"
            "from pathlib import Path\n"
            f"checks = { {case: sorted(labels) for case, labels in ASSERTIONS.items()}!r}\n"
            "case = sys.argv[1]\n"
            "assert Path(os.environ['PLAINNVR_VM_ISO']).read_text().startswith('Disposable ISO fixture')\n"
            "assert Path(os.environ['PLAINNVR_VM_BUNDLE']).read_text().startswith('Disposable RAUC fixture')\n"
            "assert Path(os.environ['PLAINNVR_VM_TEST_CERT']).exists()\n"
            "print(f'DISPOSABLE TEST FIXTURE ONLY for {case}.')\n"
            f"if case == {failure_case!r}: sys.exit(3)\n"
            f"for checkpoint in checks[case][{1 if omit_checkpoint else 0}:]: print('CHECK ' + checkpoint)\n"
        )
        self.args.matrix.chmod(0o700)

    def test_full_fixture_producer_and_private_verification(self):
        self.write_matrix()
        producer.run_matrix(self.args)
        producer.verify_private(self.args)
        manifest = json.loads((self.args.output / "vm-manifest.json").read_bytes())
        self.assertEqual(manifest["source_commit"], self.source)
        self.assertEqual(manifest["tests"].keys(), ASSERTIONS.keys())
        # Exercise the actual hosted-verifier commands on the private
        # producer's exact fixture bytes. The fixture key never leaves this
        # temporary trusted directory and no Actions workflow is dispatched.
        work = self.root / "hosted-fixture"
        trust = work / "build/release/os-vm-allowed-signers"
        trust.parent.mkdir(parents=True)
        trust.write_bytes(self.signers.read_bytes())
        verifier = PRODUCER.with_name("verify-vm-qualification.py").resolve()
        env = dict(os.environ, STAGE=self.args.stage, VERSION=self.args.version, SOURCE=self.args.source_commit,
                   ARTIFACT_ID=self.args.artifact_id, ARCHIVE_SHA256=self.args.archive_sha256,
                   ISO_SHA256=self.args.installer_sha256, BUNDLE_SHA256=self.args.bundle_sha256,
                   GITHUB_RUN_ID="11", GITHUB_RUN_ATTEMPT="1",
                   VM_MANIFEST=(self.args.output / "vm-manifest.json").read_text(),
                   VM_SIGNATURE=(self.args.output / "vm-manifest.json.sig").read_text())
        for args in (("verify",), *(("check", case) for case in ASSERTIONS), ("receipt",)):
            subprocess.run([sys.executable, str(verifier), *args], cwd=work, env=env, check=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        receipt = json.loads((work / "qualification.json").read_bytes())
        self.assertEqual(receipt["vm_manifest_sha256"], sha256(self.args.output / "vm-manifest.json"))
        self.assertEqual(receipt["private_evidence_archive_sha256"], manifest["private_evidence_archive_sha256"])
        self.assertEqual(receipt["artifact_id"], 71)
        with (self.args.output / "private-vm-evidence.zip").open("ab") as archive:
            archive.write(b"tampered")
        with self.assertRaisesRegex(ValueError, "Private VM archive digest mismatch"):
            producer.verify_private(self.args)

    def test_failed_case_retains_log_without_attestation(self):
        self.write_matrix(failure_case="media")
        with self.assertRaisesRegex(ValueError, "VM case media failed"):
            producer.run_matrix(self.args)
        self.assertTrue((self.args.output / "logs" / "media.log").exists())
        self.assertFalse((self.args.output / "vm-manifest.json.sig").exists())

    def test_missing_checkpoint_cannot_be_signed(self):
        self.write_matrix(omit_checkpoint=True)
        with self.assertRaisesRegex(ValueError, "missing, repeating or adding"):
            producer.run_matrix(self.args)
        self.assertFalse((self.args.output / "vm-manifest.json.sig").exists())

    def test_wrong_exact_bundle_rejected_before_case_execution(self):
        self.write_matrix()
        self.args.bundle_sha256 = "f" * 64
        with self.assertRaisesRegex(ValueError, "Artifact digest mismatch"):
            producer.run_matrix(self.args)
        self.assertEqual(list((self.args.output / "logs").iterdir()), [])
