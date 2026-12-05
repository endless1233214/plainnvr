import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().with_name("go-binary-scan.sh")


class GoBinaryScan(unittest.TestCase):
    def run_scan(self, tool_status, *, valid_binary=True):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            for name, body in {
                "go": "printf 'go2rtc: go1.27.4\n\tpath\tgithub.com/AlexxIT/go2rtc\n'",
                "govulncheck": 'printf "%s\n" "GO-2026-6278 fixture"; exit "$TOOL_STATUS"',
            }.items():
                tool = directory / name
                tool.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
                tool.chmod(0o755)
            binary = directory / "go2rtc"
            if valid_binary:
                binary.write_bytes(b"fixture")
            env = {**os.environ, "PATH": f"{directory}:{os.environ['PATH']}", "TOOL_STATUS": str(tool_status)}
            return subprocess.run(["bash", SCRIPT, directory, binary], env=env, capture_output=True, text=True)

    def test_clean_binary(self):
        result = self.run_scan(0)
        self.assertEqual(result.returncode, 0)

    def test_confirmed_finding_is_independent_of_trivy(self):
        result = self.run_scan(3)
        self.assertEqual(result.returncode, 5)
        self.assertIn("Confirmed Go binary vulnerabilities", result.stdout)
        self.assertIn("GO-2026-6278", result.stdout)

    def test_scanner_failure(self):
        result = self.run_scan(1)
        self.assertEqual(result.returncode, 3)
        self.assertIn("Go advisory scan unavailable", result.stdout)

    def test_missing_binary(self):
        result = self.run_scan(1, valid_binary=False)
        self.assertEqual(result.returncode, 2)
        self.assertIn("Incomplete Go inventory", result.stdout)
