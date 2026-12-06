import importlib
import tempfile
import unittest
from pathlib import Path

scan = importlib.import_module("go2rtc-source-scan")


class Go2rtcSourceScanTests(unittest.TestCase):
    def test_legacy_requires_exact_image_and_executable(self):
        info = scan.inventory(scan.LEGACY_IMAGE, "go2rtc version 1.9.14", scan.LEGACY_BINARY, "")
        self.assertIsNone(info["patch_sha256"])
        with self.assertRaises(ValueError):
            scan.inventory("different image", "go2rtc version 1.9.14", scan.LEGACY_BINARY, "")

    def test_patched_record_requires_matching_executable(self):
        record = (f"upstream_version=1.9.14\nsource_sha256={scan.SOURCE}\n"
                  f"patch_sha256={scan.PATCH}\nbinary_sha256={'f' * 64}\n")
        self.assertEqual(scan.inventory("candidate", "1.9.14", "f" * 64, record)["patch_sha256"], scan.PATCH)
        with self.assertRaises(ValueError):
            scan.inventory("candidate", "1.9.14", "e" * 64, record)

    def test_confirmed_application_finding_survives_feed_failure(self):
        def unavailable(*args, **kwargs):
            raise TimeoutError("feed unreachable")

        info = scan.inventory(scan.LEGACY_IMAGE, "1.9.14", scan.LEGACY_BINARY, "")
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(scan.report(info, Path(directory), unavailable), scan.monitor.CONFIRMED_VULNERABILITY)
