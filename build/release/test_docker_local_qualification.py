"""Disposable signatures and bytes for local Docker release admission."""
import importlib.util
import json
import subprocess
import tempfile
import unittest
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

MODULE = Path(__file__).with_name("docker-local-qualification.py")
spec = importlib.util.spec_from_file_location("local_qualification", MODULE)
local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)


class SignedLocalEvidence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.records = self.root / "records"
        self.records.mkdir()
        self.key = self.root / "evidence-key"
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(self.key)], check=True)
        public = self.key.with_suffix(".pub").read_text().strip()
        self.signers = self.root / "allowed-signers"
        self.signers.write_text(
            f'plainnvr-docker-evidence namespaces="plainnvr-docker-qualification" {public}\n'
            f'plainnvr-docker-builder namespaces="plainnvr-docker-build" {public}\n')
        self.now = datetime(2026, 12, 10, 18, tzinfo=timezone.utc)
        self.env = dict(GITHUB_REPOSITORY="owner/plainnvr", GITHUB_REPOSITORY_OWNER="owner", VERSION="0.1.8", SOURCE="e" * 40,
                        MANIFEST_DIGEST="sha256:" + "a" * 64, ARCHIVE_DIGEST="sha256:" + "b" * 64)
        self.record = dict(schema=1, repository="owner/plainnvr", version="0.1.8", source_commit=self.env["SOURCE"],
                           manifest_digest=self.env["MANIFEST_DIGEST"],
                           archive_sha256=self.env["ARCHIVE_DIGEST"],
                           config_digest="sha256:" + "c" * 64,
                           source_tar_sha256="sha256:" + "d" * 64,
                           dockerfile_sha256="sha256:" + "e" * 64,
                           build_provenance_sha256="sha256:" + "f" * 64,
                           evidence_zip_sha256="sha256:" + "0" * 64,
                           builder_id=local.BUILDER_ID, layer_digests=["sha256:" + "1" * 64],
                           shipped_sha256={name: "sha256:" + "2" * 64 for name in local.SHIPPED},
                           base_image_digests={name: "sha256:" + "3" * 64 for name in (
                               "docker.io/library/alpine:3.24",
                               "docker.io/library/python:3.14.11-alpine3.24",
                               "docker.io/library/golang:1.27.5-alpine3.24")},
                           finished_at=(self.now - timedelta(days=1)).isoformat(),
                           evidence={name: "sha256:" + "4" * 64 for name in local.REQUIRED},
                           cases={case: {"result": "pass", "evidence": name}
                                  for case, name in local.CASES.items()})
        self.write_record()

    def write_record(self):
        stem = self.env["MANIFEST_DIGEST"][7:]
        self.path = self.records / f"{stem}.json"
        self.path.write_text(json.dumps(self.record, sort_keys=True))
        self.path.with_suffix(".json.sig").unlink(missing_ok=True)
        subprocess.run(["ssh-keygen", "-Y", "sign", "-f", str(self.key),
                        "-n", "plainnvr-docker-qualification", str(self.path)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        signature = self.path.with_suffix(".json.sig")
        self.env["LOCAL_ATTESTATION_DIGEST"] = local.hash_file(self.path)
        review = dict(repository="owner/plainnvr", reviewer="owner", decision="accept-local-qualification",
                      source_commit=self.env["SOURCE"], manifest_digest=self.env["MANIFEST_DIGEST"],
                      attestation_sha256=local.hash_file(self.path),
                      signature_sha256=local.hash_file(signature), reviewed_at=self.now.isoformat())
        self.review = self.records / f"{stem}.review.json"
        self.review.write_text(json.dumps(review))

    def check(self):
        return local.identity(self.env, self.records, self.signers, self.now)

    def test_trusted_complete_evidence(self):
        self.assertEqual(self.check()["manifest_digest"], self.env["MANIFEST_DIGEST"])

    def test_changed_attestation_is_rejected(self):
        self.path.write_bytes(self.path.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "attestation digest"):
            self.check()

    def test_wrong_source_is_rejected(self):
        self.env["SOURCE"] = "f" * 40
        with self.assertRaisesRegex(ValueError, "different release bytes or source"):
            self.check()

    def test_incomplete_build_evidence_is_rejected(self):
        del self.record["evidence"]["docker-build.log"]
        self.write_record()
        with self.assertRaisesRegex(ValueError, "Incomplete signed raw evidence"):
            self.check()

    def test_stale_review_is_rejected(self):
        review = json.loads(self.review.read_text())
        review["reviewed_at"] = (self.now - timedelta(days=8)).isoformat()
        self.review.write_text(json.dumps(review))
        with self.assertRaisesRegex(ValueError, "stale"):
            self.check()

    def test_untrusted_signature_is_rejected(self):
        self.signers.write_text("# no approved key\n")
        with self.assertRaises(subprocess.CalledProcessError):
            self.check()

    def test_altered_archive_is_rejected(self):
        archive = self.root / "image.tar"
        archive.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Original OCI archive digest mismatch"):
            local.verify_original_oci(archive, self.record, {}, self.signers)

    def test_incomplete_private_evidence_is_rejected(self):
        archive = self.root / "evidence.zip"
        with zipfile.ZipFile(archive, "w") as output:
            output.writestr("source.tar", b"source")
        self.record["evidence_zip_sha256"] = local.hash_file(archive)
        with self.assertRaisesRegex(ValueError, "missing, duplicate or unexpected"):
            local.read_evidence(archive, self.record)


if __name__ == "__main__":
    unittest.main()
