#!/usr/bin/env python3
"""Exercise release qualification provenance without contacting GitHub."""
import hashlib
import importlib.util
import io
import json
import unittest
import zipfile
from pathlib import Path


spec = importlib.util.spec_from_file_location("release_evidence", Path(__file__).with_name("verify-release-evidence.py"))
control = importlib.util.module_from_spec(spec)
spec.loader.exec_module(control)


class ReleaseEvidenceTests(unittest.TestCase):
    def fixture(self, stage="sign"):
        self.env = {
            "GITHUB_REPOSITORY": "fixture/plainnvr", "GITHUB_SHA": "a" * 40, "DEFAULT_BRANCH": "main",
            "SOURCE": "b" * 40, "STAGE": stage, "VERSION": "0.2.4", "QUALIFICATION_RUN": "41",
            "ARTIFACT_ID": "71", "ARCHIVE_SHA256": "c" * 64, "ISO_SHA256": "d" * 64, "BUNDLE_SHA256": "e" * 64,
        }
        job, checks = control.POLICY[stage]
        self.run = {
            "workflow_id": 5, "path": control.WORKFLOW, "event": "workflow_dispatch", "head_branch": "main",
            "head_sha": self.env["GITHUB_SHA"], "head_repository": {"full_name": self.env["GITHUB_REPOSITORY"]},
            "status": "completed", "conclusion": "success", "run_attempt": 2,
        }
        self.job = {"name": job, "conclusion": "success", "steps": [
            {"name": step, "conclusion": "success"} for step in checks
        ]}
        self.input = {"expired": False, "digest": "sha256:" + self.env["ARCHIVE_SHA256"]}
        self.report = {
            "result": "pass", "stage": stage, "source_commit": self.env["SOURCE"], "artifact_id": 71,
            "archive_sha256": self.env["ARCHIVE_SHA256"], "installer_sha256": self.env["ISO_SHA256"],
            "bundle_sha256": self.env["BUNDLE_SHA256"], "run_id": 41, "run_attempt": 2,
            "tests": dict.fromkeys(checks, "pass"),
        }
        self.history = {"status": "diverged", "merge_base_commit": {"sha": "d" * 40}, "files": []}
        self.evidence = {"id": 99, "expired": False, "name": f"plainnvr-os-0.2.4-{stage}-evidence-attempt-2"}

    def check(self, corrupt=False):
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            archive.writestr("qualification.json", json.dumps(self.report))
        data = output.getvalue()
        self.evidence.update(digest="sha256:" + hashlib.sha256(data).hexdigest(), size_in_bytes=len(data))
        prefix = f"repos/{self.env['GITHUB_REPOSITORY']}/actions/"
        api = {
            "workflows/qualify-os-release.yml": {"id": 5, "path": control.WORKFLOW, "state": "active"},
            "runs/41": self.run, "runs/41/attempts/2/jobs?per_page=100": {"jobs": [self.job]},
            "artifacts/71": self.input, "runs/41/artifacts?per_page=100": {"artifacts": [self.evidence]},
            "artifacts/99/zip": data + b"corrupt" if corrupt else data,
        }
        control.verify(self.env, lambda path, **kwargs: self.history if "/compare/" in path else api[path.removeprefix(prefix)])

    def test_complete_candidate_qualification(self):
        self.fixture()
        self.check()

    def test_complete_official_qualification(self):
        self.fixture("publish")
        self.check()

    def test_wrong_producer_run(self):
        forged = {"workflow_id": 8, "path": ".github/workflows/arbitrary.yml", "event": "push",
                  "head_branch": "topic", "head_sha": "f" * 40, "head_repository": {"full_name": "fork/plainnvr"}}
        for key, value in forged.items():
            with self.subTest(key=key):
                self.fixture()
                self.run[key] = value
                with self.assertRaisesRegex(ValueError, "reviewed qualification workflow"):
                    self.check()

    def test_security_receipt_can_be_reviewed_after_qualification(self):
        self.fixture()
        self.run["head_sha"] = "f" * 40
        self.history = {
            "status": "ahead", "merge_base_commit": {"sha": self.run["head_sha"]},
            "files": [{"status": "added", "filename": "build/release/security-reviews/receipt.json"}],
        }
        self.check()
        self.history["files"].append({"status": "modified", "filename": control.WORKFLOW})
        with self.assertRaisesRegex(ValueError, "at this control revision"):
            self.check()

    def test_missing_or_skipped_required_test(self):
        for conclusion in ("missing", "skipped", "failure"):
            with self.subTest(conclusion=conclusion):
                self.fixture()
                step = self.job["steps"].pop()
                if conclusion != "missing":
                    self.job["steps"].append(dict(step, conclusion=conclusion))
                with self.assertRaisesRegex(ValueError, "required qualification test"):
                    self.check()

    def test_incorrect_artifact_or_source(self):
        forged = {"source_commit": "f" * 40, "archive_sha256": "f" * 64, "installer_sha256": "f" * 64,
                  "bundle_sha256": "f" * 64, "artifact_id": 72, "run_id": 42, "run_attempt": 1}
        for key, value in forged.items():
            with self.subTest(key=key):
                self.fixture()
                self.report[key] = value
                with self.assertRaisesRegex(ValueError, "identifies different inputs"):
                    self.check()

    def test_incomplete_report(self):
        self.fixture()
        self.report["tests"].pop(next(iter(self.report["tests"])))
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.check()

    def test_stale_evidence_from_previous_run_attempt(self):
        self.fixture()
        self.evidence["name"] = self.evidence["name"][:-1] + "1"
        with self.assertRaisesRegex(ValueError, "Missing or ambiguous"):
            self.check()

    def test_input_archive_digest(self):
        self.fixture()
        self.input["digest"] = "sha256:" + "f" * 64
        with self.assertRaisesRegex(ValueError, "input artifact's archive digest"):
            self.check()

    def test_evidence_archive_digest(self):
        self.fixture()
        with self.assertRaisesRegex(ValueError, "evidence archive digest mismatch"):
            self.check(corrupt=True)


if __name__ == "__main__":
    unittest.main()

