import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError


HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("published_image", HERE / "published-image.py")
REPORTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(REPORTER)
IMAGE = "ghcr.io/endless1233214/plainnvr@sha256:" + "a" * 64
CVE = "CVE-2026-12345"
REVISION = "2026-12-05T00:00:00.000"


def match(level=None, revision=REVISION):
    metrics = {"cvssMetricV31": [{"cvssData": {"baseSeverity": level}}]} if level else {}
    return {"cve": {"id": CVE, "lastModified": revision, "metrics": metrics}}


def disposition(status="confirmed-fixed", revision=REVISION):
    return {
        "status": status,
        "nvd_last_modified": revision,
        "severity": "MEDIUM",
        "basis": "Reviewed source evidence",
        "reference": "https://example.invalid/evidence",
    }


class AdvisoryMonitoring(unittest.TestCase):
    def report(self, records, decision=None, *, profile="expected", feed_error=None):
        review = {
            "image": IMAGE,
            "ffmpeg_version": "9.0.3",
            "config_sha256": "expected",
            "decisions": {CVE: decision} if decision else {},
        }
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = REPORTER.report_advisories(records, review, IMAGE, "9.0.3", profile, feed_error)
        return status, output.getvalue()

    def test_new_high_critical_and_unknown_matches_require_review(self):
        for level in ("HIGH", "CRITICAL", None):
            with self.subTest(level=level):
                status, result = self.report([match(level)])
                self.assertEqual(status, REPORTER.REVIEW_REQUIRED)
                self.assertIn(f"({level or 'UNKNOWN'}) — New match", result)

    def test_revised_high_critical_and_unknown_matches_invalidate_decision(self):
        for level in ("HIGH", "CRITICAL", None):
            with self.subTest(level=level):
                status, result = self.report([match(level, "revised")], disposition())
                self.assertEqual(status, REPORTER.REVIEW_REQUIRED)
                self.assertIn("Stale dispositions (1)", result)
                self.assertIn("Current dispositions (0)", result)

    def test_current_decision_satisfies_review(self):
        status, result = self.report([match("HIGH")], disposition())
        self.assertEqual(status, 0)
        self.assertIn("Current dispositions (1)", result)

    def test_new_medium_match_is_visible(self):
        status, result = self.report([match("MEDIUM")])
        self.assertEqual(status, 0)
        self.assertIn("Pending applicability reviews (1)", result)

    def test_insufficient_evidence_stays_pending_with_or_without_feed_match(self):
        for records in ([match("MEDIUM")], []):
            status, result = self.report(records, disposition("insufficient-evidence"))
            self.assertEqual(status, REPORTER.REVIEW_REQUIRED)
            self.assertIn("Insufficient evidence.", result)

    def test_confirmed_unresolved_survives_removal_stale_profile_and_feed_failure(self):
        status, result = self.report([], disposition(REPORTER.OPEN), profile="new", feed_error="timeout")
        self.assertEqual(status, REPORTER.CONFIRMED_VULNERABILITY)
        self.assertIn("retained from recorded evidence", result)
        self.assertIn("Stale review profile", result)
        self.assertIn("Feed failure", result)

    def test_wrong_profile_is_review_required_even_without_matches(self):
        status, result = self.report([], profile="new")
        self.assertEqual(status, REPORTER.REVIEW_REQUIRED)
        self.assertIn("Stale review profile", result)

    def test_failed_feed_has_its_own_status(self):
        status, result = self.report([], feed_error="timeout")
        self.assertEqual(status, REPORTER.FEED_UNAVAILABLE)
        self.assertIn("Feed failure", result)

    def test_feed_exception_uses_feed_status_in_ffmpeg_entry_point(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            version, config, review, output = (directory / item for item in ("version", "config", "review", "nvd"))
            version.write_text("ffmpeg version 9.0.3 Copyright\n", encoding="utf-8")
            config.write_text("sample", encoding="utf-8")
            review.write_text(json.dumps({
                "image": IMAGE, "ffmpeg_version": "9.0.3",
                "config_sha256": REPORTER.hashlib.sha256(b"sample").hexdigest(), "decisions": {},
            }), encoding="utf-8")
            with patch.object(REPORTER, "urlopen", side_effect=URLError("unavailable")), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(REPORTER.report_ffmpeg(IMAGE, version, config, review, output), REPORTER.FEED_UNAVAILABLE)
            self.assertFalse(output.exists())

    def test_truncated_feed_is_rejected(self):
        pages = [
            {"startIndex": 0, "totalResults": 2, "vulnerabilities": [match("HIGH")]},
            {"startIndex": 1, "totalResults": 2, "vulnerabilities": []},
        ]
        with patch.object(REPORTER, "urlopen", side_effect=[io.StringIO(json.dumps(page)) for page in pages]):
            with self.assertRaisesRegex(ValueError, "incomplete"):
                REPORTER.fetch_advisories("9.0.3")

    def test_release_manifest_uses_immutable_image_and_existing_review(self):
        manifest, review = REPORTER.release_manifest(HERE / "published-release.json")
        self.assertRegex(manifest["image"], "@sha256:[0-9a-f]{64}$")
        self.assertEqual(manifest["image"], json.loads(review.read_text(encoding="utf-8"))["image"])

    def test_incomplete_inventory_has_its_own_exit_status(self):
        with tempfile.TemporaryDirectory() as temporary:
            report = Path(temporary) / "trivy"
            report.write_text(json.dumps({"Metadata": {"RepoDigests": [IMAGE]}, "Results": []}), encoding="utf-8")
            args = ["published-image.py", "trivy", IMAGE, str(report)]
            with patch("sys.argv", args), contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(REPORTER.main(), REPORTER.INVENTORY_INCOMPLETE)
            self.assertIn("Incomplete inventory", output.getvalue())
