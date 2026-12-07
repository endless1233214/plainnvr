"""Verify missing, stale and conflicting security decisions fail closed."""
import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

path = Path(__file__).with_name("verify-security-review.py")
spec = importlib.util.spec_from_file_location("security_review", path)
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


class SecurityReviewTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 6, tzinfo=timezone.utc)
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.artifact = "a" * 64
        self.env = {"MANIFEST_DIGEST": "sha256:" + self.artifact, "VERSION": "0.1.8",
                    "SOURCE": "b" * 40, "GITHUB_REPOSITORY_OWNER": "fixture-owner"}
        self.finding = {"id": "CVE-2025-25468", "status": "owner-accepted-unresolved",
                        "basis": "Attribution evidence remains inconclusive.",
                        "evidence": "https://example.test/attribution",
                        "accepted_by": self.env["GITHUB_REPOSITORY_OWNER"], "mitigation": "Documented restriction."}
        self.record = {"product": "docker", "version": self.env["VERSION"], "source_commit": self.env["SOURCE"],
                       "artifacts": {"manifest": self.env["MANIFEST_DIGEST"]},
                       "reviewer": self.env["GITHUB_REPOSITORY_OWNER"], "reviewed_at": self.now.isoformat(),
                       "evidence_sha256": "sha256:" + "c" * 64, "evidence_ref": "https://example.test/evidence",
                       "checks": dict.fromkeys(verify.COVERAGE["docker"], "archived scan"),
                       "findings": [self.finding]}

    def read(self, kind="docker"):
        (self.root / (self.artifact + ".json")).write_text(json.dumps(self.record))
        return verify.read_review(kind, self.env, self.root, self.now)

    def test_exact_docker_and_os_inputs(self):
        self.assertEqual(self.read()["product"], "docker")
        self.env.update(ISO_SHA256="e" * 64, BUNDLE_SHA256=self.artifact)
        self.record.update(product="os",
                           artifacts={"installer": "sha256:" + self.env["ISO_SHA256"],
                                      "bundle": "sha256:" + self.env["BUNDLE_SHA256"]},
                           checks=dict.fromkeys(verify.COVERAGE["os"], "archived scan"))
        self.assertEqual(self.read("os")["product"], "os")
        self.env["ISO_SHA256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "exact artifact bytes"):
            self.read("os")

    def test_rejects_stale_and_duplicate_advisories(self):
        self.record["reviewed_at"] = (self.now - timedelta(days=8)).isoformat()
        with self.assertRaisesRegex(ValueError, "within seven days"):
            self.read()
        self.record["reviewed_at"] = self.now.isoformat()
        self.record["findings"].append(dict(self.finding))
        with self.assertRaisesRegex(ValueError, "duplicate advisory ID"):
            self.read()

    def test_unresolved_requires_an_explicit_owner_decision(self):
        self.finding["status"] = "confirmed-applicable"
        with self.assertRaisesRegex(ValueError, "without clearance"):
            self.read()
        self.finding.update(status="owner-accepted-unresolved", accepted_by="other")
        with self.assertRaisesRegex(ValueError, "explicit owner disposition"):
            self.read()

    def test_preserves_pending_disposition_and_required_coverage(self):
        self.record["findings"] = []
        with self.assertRaisesRegex(ValueError, "25468"):
            self.read()
        self.record["findings"] = [self.finding]
        del self.record["checks"]["expat"]
        with self.assertRaisesRegex(ValueError, "security coverage"):
            self.read()