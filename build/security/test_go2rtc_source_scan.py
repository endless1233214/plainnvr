import importlib
import tempfile
import unittest
from pathlib import Path

scan = importlib.import_module("go2rtc-source-scan")
LEGACY_IMAGE = "ghcr.io/endless1233214/plainnvr@sha256:9acf708b9d668b7bee4087ab7bfa106ccac756fe10a36ae035bc83b2e7a2706b"
LEGACY_BINARY = "bd2e4a7af5be308f542c3749a0655a10baf3cdba3d096efa9fa0d57f7e2abff4"



class Go2rtcSourceScanTests(unittest.TestCase):
    def test_legacy_requires_exact_image_and_executable(self):
        info = scan.inventory(LEGACY_IMAGE, "go2rtc version 1.9.14", LEGACY_BINARY, "")
        self.assertIsNone(info["patch_sha256"])
        with self.assertRaises(ValueError):
            scan.inventory("different image", "go2rtc version 1.9.14", LEGACY_BINARY, "")

    def test_latest_and_016_share_one_canonical_advisory_target(self):
        releases = scan.legacy_images()
        matches = [(image, entry) for image, entry in releases.items() if "latest" in entry["aliases"]]
        self.assertEqual(len(matches), 1)
        image, entry = matches[0]
        info = scan.inventory(image, "1.9.14", entry["binary_sha256"], "")
        self.assertEqual(info["aliases"], ["0.1.6", "latest"])
        self.assertIsNone(info["patch_sha256"])

    def test_patched_record_requires_matching_executable(self):
        record = (f"upstream_version=1.9.14\nsource_sha256={scan.SOURCE}\n"
                  f"patch_sha256={scan.PATCH}\nbinary_sha256={'f' * 64}\n")
        self.assertEqual(scan.inventory("candidate", "1.9.14", "f" * 64, record)["patch_sha256"], scan.PATCH)
        with self.assertRaises(ValueError):
            scan.inventory("candidate", "1.9.14", "e" * 64, record)

    def test_confirmed_application_finding_survives_feed_failure(self):
        def unavailable(*args, **kwargs):
            raise TimeoutError("feed unreachable")

        info = scan.inventory(LEGACY_IMAGE, "1.9.14", LEGACY_BINARY, "")
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(scan.report(info, Path(directory), unavailable), scan.monitor.CONFIRMED_VULNERABILITY)
