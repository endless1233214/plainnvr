"""Verify missing, stale and conflicting security decisions fail closed."""
import hashlib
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
        self.finding = {"id": "CVE-2025-25468", "applicability": "uncertain-attribution",
                        "status": "separate-owner-decision", "basis": "Conflicting attribution.",
                        "evidence": "https://example.test/attribution"}
        self.record = {"product": "docker", "version": self.env["VERSION"], "source_commit": self.env["SOURCE"],
                       "artifacts": {"manifest": self.env["MANIFEST_DIGEST"]},
                       "reviewer": self.env["GITHUB_REPOSITORY_OWNER"], "reviewed_at": self.now.isoformat(),
                       "evidence_sha256": "sha256:" + "c" * 64, "evidence_ref": "https://example.test/evidence",
                       "checks": dict.fromkeys(verify.COVERAGE["docker"], "archived scan"),
                       "findings": [self.finding]}

    def write_decision(self, overrides=None):
        fields = ("product", "version", "source_commit", "artifacts", "reviewer")
        decision = {key: self.record[key] for key in fields}
        decision.update(advisory=self.finding["id"], decision="allow-uncertain-attribution",
                        attribution_rationale="The published product name and source differ.",
                        remaining_uncertainty="The upstream record does not identify the commit.",
                        mitigation="Documented restriction.", evidence_ref=self.finding["evidence"],
                        evidence_sha256="sha256:" + "d" * 64, decided_at=self.now.isoformat())
        decision.update(overrides or {})
        folder = self.root / "decisions"
        folder.mkdir(exist_ok=True)
        data = json.dumps(decision).encode()
        (folder / (self.artifact + "-CVE-2025-25468.json")).write_bytes(data)
        self.finding["decision_sha256"] = "sha256:" + hashlib.sha256(data).hexdigest()

    def read(self, kind="docker"):
        (self.root / (self.artifact + ".json")).write_text(json.dumps(self.record))
        return verify.read_review(kind, self.env, self.root, self.now)

    def test_exact_docker_and_os_inputs(self):
        self.write_decision()
        self.assertEqual(self.read()["product"], "docker")
        self.env.update(ISO_SHA256="e" * 64, BUNDLE_SHA256=self.artifact)
        self.record.update(product="os",
                           artifacts={"installer": "sha256:" + self.env["ISO_SHA256"],
                                      "bundle": "sha256:" + self.env["BUNDLE_SHA256"]},
                           checks=dict.fromkeys(verify.COVERAGE["os"], "archived scan"))
        self.write_decision()
        self.assertEqual(self.read("os")["product"], "os")
        self.env["ISO_SHA256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "exact artifact bytes"):
            self.read("os")

    def test_rejects_stale_and_duplicate_advisories(self):
        self.write_decision()
        self.record["reviewed_at"] = (self.now - timedelta(days=8)).isoformat()
        with self.assertRaisesRegex(ValueError, "within seven days"):
            self.read()
        self.record["reviewed_at"] = self.now.isoformat()
        self.record["findings"].append(dict(self.finding))
        with self.assertRaisesRegex(ValueError, "duplicate advisory ID"):
            self.read()

    def test_confirmed_applicable_blocks_even_with_owner_decision(self):
        self.write_decision()
        self.finding["applicability"] = "confirmed-applicable"
        with self.assertRaisesRegex(ValueError, "without clearance"):
            self.read()
        self.finding["status"] = "owner-accepted-unresolved"
        with self.assertRaisesRegex(ValueError, "without clearance"):
            self.read()
        self.finding["status"] = "fixed"
        del self.finding["decision_sha256"]
        self.assertEqual(self.read()["product"], "docker")

    def test_uncertain_requires_exact_separate_current_owner_decision(self):
        with self.assertRaisesRegex(ValueError, "separate owner attribution decision"):
            self.read()
        self.write_decision({"reviewer": "other"})
        with self.assertRaisesRegex(ValueError, "explicit owner attribution decision"):
            self.read()
        self.write_decision({"decided_at": (self.now - timedelta(days=8)).isoformat()})
        with self.assertRaisesRegex(ValueError, "must be current"):
            self.read()
        self.write_decision()
        self.finding["decision_sha256"] = "sha256:" + "0" * 64
        with self.assertRaisesRegex(ValueError, "decision digest mismatch"):
            self.read()

    def test_preserves_pending_disposition_and_required_coverage(self):
        self.record["findings"] = []
        with self.assertRaisesRegex(ValueError, "25468"):
            self.read()
        self.record["findings"] = [self.finding]
        del self.record["checks"]["expat"]
        with self.assertRaisesRegex(ValueError, "security coverage"):
            self.read()