"""Focused fixture tests for missing, stale and conflicting security evidence."""
import hashlib
import base64
import importlib.util
import json
import os
import tempfile
import unittest
from unittest import mock
from datetime import datetime, timedelta, timezone
from pathlib import Path

path = Path(__file__).with_name("verify-security-review.py")
spec = importlib.util.spec_from_file_location("security_review", path)
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


class SecurityReviewTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 7, tzinfo=timezone.utc)
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.artifact = "a" * 64
        self.env = {"MANIFEST_DIGEST": "sha256:" + self.artifact, "VERSION": "0.1.8",
                    "SOURCE": "b" * 40, "GITHUB_REPOSITORY_OWNER": "fixture-owner",
                    "ISO_SHA256": "e" * 64, "BUNDLE_SHA256": self.artifact}
        self.attribution = "CVE-2025-25468"
        self.make_record("docker")

    def make_record(self, kind):
        identities = {"manifest": self.env["MANIFEST_DIGEST"]} if kind == "docker" else {
            "installer": "sha256:" + self.env["ISO_SHA256"], "bundle": "sha256:" + self.env["BUNDLE_SHA256"]
        }
        self.findings = {advisory: self.mock_finding(advisory) for advisory in verify.REQUIRED[kind]}
        self.finding = self.findings[self.attribution]
        self.finding.update(applicability="uncertain-attribution", status="separate-owner-decision")
        self.record = {"product": kind, "version": self.env["VERSION"], "source_commit": self.env["SOURCE"],
                       "artifacts": identities, "reviewer": self.env["GITHUB_REPOSITORY_OWNER"],
                       "reviewed_at": self.now.isoformat(),
                       "checks": {label: ["scan.json"] for label in verify.COVERAGE[kind]},
                       "findings": list(self.findings.values())}
        self.index = {key: self.record[key] for key in ("product", "version", "source_commit", "artifacts")}
        self.evidence = self.root / "evidence" / self.artifact
        self.evidence.mkdir(parents=True, exist_ok=True)
        self.scan = self.evidence / "scan.json"
        self.scan.write_bytes(b'{"fixture": true}')
        self.index.update(collected_at=self.now.isoformat(), files={"scan.json": verify.file_digest(self.scan)},
                          tracked_advisories=[])

    @staticmethod
    def mock_finding(advisory):
        return {"id": advisory, "applicability": "confirmed-applicable", "status": "fixed",
                "basis": "Fixture represents reviewed source and exact-artifact fix evidence.",
                "evidence": "https://example.test/finding", "evidence_file": "scan.json"}

    def write_index(self):
        content = json.dumps(self.index).encode()
        (self.evidence / "index.json").write_bytes(content)
        self.record["evidence_sha256"] = "sha256:" + hashlib.sha256(content).hexdigest()

    def write_decision(self, overrides=None):
        fields = ("product", "version", "source_commit", "artifacts", "reviewer")
        decision = {key: self.record[key] for key in fields}
        decision.update(advisory=self.finding["id"], decision="allow-uncertain-attribution",
                        attribution_rationale="The published product name and source differ.",
                        remaining_uncertainty="The upstream record does not identify the commit.",
                        mitigation="Documented restriction.", evidence_ref=self.finding["evidence"],
                        evidence_file="scan.json", evidence_sha256=self.index["files"]["scan.json"],
                        decided_at=self.now.isoformat())
        decision.update(overrides or {})
        folder = self.root / "decisions"
        folder.mkdir(exist_ok=True)
        data = json.dumps(decision).encode()
        (folder / (self.artifact + "-CVE-2025-25468.json")).write_bytes(data)
        self.finding["decision_sha256"] = "sha256:" + hashlib.sha256(data).hexdigest()

    def read(self, kind="docker", update_index=True):
        if update_index:
            self.write_index()
        (self.root / (self.artifact + ".json")).write_text(json.dumps(self.record), encoding="utf-8")
        return verify.read_review(kind, self.env, self.root, self.now)

    def test_exact_docker_and_os_inputs(self):
        self.write_decision()
        self.assertEqual(self.read()["product"], "docker")
        self.make_record("os")
        self.write_decision()
        self.assertEqual(self.read("os")["product"], "os")
        self.env["ISO_SHA256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "exact artifact bytes"):
            self.read("os")

    def test_docker_requires_current_ffmpeg_go_and_tapo_dispositions(self):
        self.write_decision()
        for advisory in ("CVE-2026-119586", "CVE-2026-150003", "CVE-2026-151033", "GO-2026-5932", "CODEQL-23"):
            self.assertIn(advisory, verify.REQUIRED["docker"])
            original = self.record["findings"]
            self.record["findings"] = [item for item in original if item["id"] != advisory]
            with self.assertRaisesRegex(ValueError, "Missing required advisory dispositions"):
                self.read()
            self.record["findings"] = original

    def test_rejects_stale_reviews_and_duplicate_aliases(self):
        self.write_decision()
        self.record["reviewed_at"] = (self.now - timedelta(days=8)).isoformat()
        with self.assertRaisesRegex(ValueError, "within seven days"):
            self.read()
        self.record["reviewed_at"] = self.now.isoformat()
        self.record["findings"].append(self.mock_finding("GHSA-w67g-5rqw-f597"))
        with self.assertRaisesRegex(ValueError, "Duplicate advisory ID"):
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
        self.write_decision({"evidence_sha256": "sha256:" + "0" * 64})
        with self.assertRaisesRegex(ValueError, "matching immutable evidence"):
            self.read()
        self.write_decision()
        self.finding["decision_sha256"] = "sha256:" + "0" * 64
        with self.assertRaisesRegex(ValueError, "decision digest mismatch"):
            self.read()

    def test_os_grub_decision_requires_exact_bytes_independent_review_and_unpatched_risk(self):
        self.env.update(VERSION="0.2.4", SOURCE="c" * 40,
                        ISO_SHA256="e" * 64)
        self.make_record("os")
        self.write_decision()
        grub = self.findings[verify.OS_CONDITIONAL_DECISION]
        grub["status"] = "owner-accepted-conditional"
        fields = ("product", "version", "source_commit", "artifacts", "reviewer")
        decision = {key: self.record[key] for key in fields}
        decision.update(advisory=verify.OS_CONDITIONAL_DECISION,
                        decision="accept-conditional-grub-risk", affected_unpatched=True,
                        exposure_conditions="Writable unsigned installer boot material under signed GRUB.",
                        controlled_media="Verify ISO checksum and control removable media.",
                        remaining_risk="The Debian GRUB package remains vulnerable.",
                        secure_boot_limit="Installed Secure Boot is unsupported.",
                        installed_boot_exposure="The installed loader is unchanged by RAUC.",
                        monitoring="Track the supported Debian correction.",
                        independent_review={"reviewer": "fixture-independent",
                                            "pull_request": "https://github.com/fixture-owner/plainnvr/pull/80",
                                            "draft_path": "docs/qualification/fixture/GRUB-OWNER-DECISION-DRAFT.md",
                                            "draft_sha256": "sha256:" + "a" * 64,
                                            "conclusion": "approved-exact-artifact-risk",
                                            "reviewed_at": self.now.isoformat()},
                        evidence_ref=grub["evidence"], evidence_file="scan.json",
                        evidence_sha256=self.index["files"]["scan.json"], decided_at=self.now.isoformat())
        folder = self.root / "decisions"
        folder.mkdir(exist_ok=True)
        decision_path = folder / (self.artifact + "-" + verify.OS_CONDITIONAL_DECISION + ".json")

        def write_decision():
            data = json.dumps(decision).encode()
            decision_path.write_bytes(data)
            grub["decision_sha256"] = "sha256:" + hashlib.sha256(data).hexdigest()

        with self.assertRaisesRegex(ValueError, "separate exact-artifact owner decision"):
            self.read("os")
        write_decision()
        # The fixture has no real PR or token; exercise the production-only
        # live-review call without making a network request in CI.
        with mock.patch.dict("os.environ", {"GITHUB_ACTIONS": "true"}), \
                mock.patch.object(verify, "verify_live_independent_review") as live_review:
            self.assertEqual(self.read("os")["product"], "os")
            live_review.assert_called_once()
        decision["independent_review"]["reviewer"] = "fixture-owner"
        write_decision()
        with self.assertRaisesRegex(ValueError, "independent exact-artifact review"):
            self.read("os")
        decision["independent_review"]["reviewer"] = "fixture-independent"
        write_decision()
        decision["affected_unpatched"] = False
        write_decision()
        with self.assertRaisesRegex(ValueError, "affected, unpatched"):
            self.read("os")
        decision["affected_unpatched"] = True
        write_decision()
        decision["decided_at"] = (self.now - timedelta(days=8)).isoformat()
        write_decision()
        with self.assertRaisesRegex(ValueError, "must be current"):
            self.read("os")
        decision["decided_at"] = self.now.isoformat()
        decision["evidence_sha256"] = "sha256:" + "0" * 64
        write_decision()
        with self.assertRaisesRegex(ValueError, "matching immutable evidence"):
            self.read("os")
        decision["evidence_sha256"] = self.index["files"]["scan.json"]
        write_decision()
        grub["decision_sha256"] = "sha256:" + "0" * 64
        with self.assertRaisesRegex(ValueError, "decision digest mismatch"):
            self.read("os")
        write_decision()
        self.env["ISO_SHA256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "exact artifact bytes"):
            self.read("os")
        self.env["ISO_SHA256"] = "e" * 64
        grub["status"] = "fixed"
        del grub["decision_sha256"]
        other = self.findings["CVE-2026-139281"]
        other["status"] = "owner-accepted-conditional"
        with self.assertRaisesRegex(ValueError, "without clearance"):
            self.read("os")
        other["status"] = "fixed"
        extra = self.findings["CVE-2026-138620"]
        extra["status"] = "owner-accepted-conditional"
        with self.assertRaisesRegex(ValueError, "separate exact-artifact owner decision"):
            self.read("os")
        decision["advisory"] = extra["id"]
        decision["evidence_ref"] = extra["evidence"]
        extra_data = json.dumps(decision).encode()
        (folder / (self.artifact + "-" + extra["id"] + ".json")).write_bytes(extra_data)
        extra["decision_sha256"] = "sha256:" + hashlib.sha256(extra_data).hexdigest()
        with mock.patch.object(verify, "verify_live_independent_review") as live_review:
            self.assertEqual(self.read("os")["product"], "os")
            if os.environ.get("GITHUB_ACTIONS") == "true":
                live_review.assert_called_once_with(
                    {key: self.record[key] for key in fields},
                    decision["independent_review"], extra["id"])

    def test_required_and_new_tracked_findings(self):
        self.write_decision()
        self.record["findings"].remove(self.findings["CVE-2026-139881"])
        with self.assertRaisesRegex(ValueError, "Missing required advisory dispositions: CVE-2026-139881"):
            self.read()
        self.record["findings"].append(self.findings["CVE-2026-139881"])
        self.index["tracked_advisories"] = ["GO-2026-9999"]
        with self.assertRaisesRegex(ValueError, "Missing required advisory dispositions: GO-2026-9999"):
            self.read()

    def test_current_os_grub_ffmpeg_and_codeql_alerts_cannot_be_omitted(self):
        self.make_record("os")
        self.write_decision()
        for advisory in ("CVE-2026-138620", "CVE-2026-151041", "CODEQL-10"):
            finding = self.findings[advisory]
            self.record["findings"].remove(finding)
            with self.assertRaisesRegex(ValueError, advisory):
                self.read("os")
            self.record["findings"].append(finding)

    def test_live_independent_review_checks_merged_pr_head_and_draft_bytes(self):
        draft = (b"CVE-2026-136524 " + b"b" * 40 + b" sha256:" + b"e" * 64
                 + b" sha256:" + b"a" * 64)
        head = "a" * 40
        independent = {
            "reviewer": "fixture-independent",
            "pull_request": "https://github.com/fixture-owner/plainnvr/pull/80",
            "draft_path": "docs/qualification/fixture/GRUB-OWNER-DECISION-DRAFT.md",
            "draft_sha256": "sha256:" + hashlib.sha256(draft).hexdigest(),
            "reviewed_at": self.now.isoformat(),
        }
        def api(path):
            if "/contents/" in path:
                return {"content": base64.b64encode(draft).decode()}
            if path.endswith("/files?per_page=100"):
                return [{"filename": independent["draft_path"]}]
            if path.endswith("/reviews?per_page=100"):
                return [{"state": "APPROVED", "user": {"login": independent["reviewer"]},
                         "commit_id": head, "submitted_at": self.now.isoformat()}]
            return {"merged_at": self.now.isoformat(), "base": {"ref": "main"}, "head": {"sha": head}}
        with mock.patch.object(verify, "github_json", side_effect=api):
            expected = {"reviewer": "fixture-owner", "source_commit": "b" * 40,
                        "artifacts": {"installer": "sha256:" + "e" * 64,
                                      "bundle": "sha256:" + "a" * 64}}
            verify.verify_live_independent_review(expected, independent, verify.OS_CONDITIONAL_DECISION)
            independent["draft_sha256"] = "sha256:" + "0" * 64
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                verify.verify_live_independent_review(expected, independent, verify.OS_CONDITIONAL_DECISION)

    def test_verified_evidence_is_required_for_every_scope(self):
        self.write_decision()
        del self.record["checks"]["expat"]
        with self.assertRaisesRegex(ValueError, "security coverage"):
            self.read()
        self.record["checks"]["expat"] = ["unindexed.json"]
        with self.assertRaisesRegex(ValueError, "security coverage evidence for expat"):
            self.read()

    def test_index_and_file_bytes_are_verified(self):
        self.write_decision()
        self.write_index()
        (self.evidence / "index.json").write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "index digest mismatch"):
            self.read(update_index=False)
        self.scan.write_bytes(b"Changed report")
        with self.assertRaisesRegex(ValueError, "file digest mismatch"):
            self.read()
        self.scan.unlink()
        with self.assertRaisesRegex(ValueError, "Missing, empty or indirect evidence"):
            self.read()

    def test_evidence_freshness_and_identity_are_verified(self):
        self.write_decision()
        self.index["collected_at"] = (self.now - timedelta(days=8)).isoformat()
        with self.assertRaisesRegex(ValueError, "Security evidence must be current"):
            self.read()
        self.index["collected_at"] = self.now.isoformat()
        self.index["source_commit"] = "f" * 40
        with self.assertRaisesRegex(ValueError, "Security evidence describes different artifact bytes or source"):
            self.read()
