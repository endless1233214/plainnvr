"""Ensure the OS import rejects altered source and artifact inputs."""

import hashlib
import importlib.util
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).with_name("verify-os-candidate-import.py")
SPEC = importlib.util.spec_from_file_location("os_candidate_import", SCRIPT)
IMPORT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(IMPORT)


def digest(data):
    return hashlib.sha256(data).hexdigest()


class CandidateImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.iso = "plainnvr-os-0.2.4-installer22-amd64.hybrid.iso"
        self.bundle = "plainnvr-os-0.2.4-amd64.CI-TEST.raucb"
        self.contents = {
            "source.tar": b"frozen source archive fixture",
            "ci-test-public.pem": b"test certificate fixture",
            self.iso: b"frozen installer fixture",
            self.bundle: b"frozen signed bundle fixture",
        }
        for name, data in self.contents.items():
            (self.root / name).write_bytes(data)
        self.args = SimpleNamespace(
            source="a" * 40, iso_name=self.iso, iso_sha256=digest(self.contents[self.iso]),
            bundle_name=self.bundle, bundle_sha256=digest(self.contents[self.bundle]),
            cert_sha256=digest(self.contents["ci-test-public.pem"]),
            source_tar=str(self.root / "source.tar"), test_cert=str(self.root / "ci-test-public.pem"),
            iso=str(self.root / self.iso), bundle=str(self.root / self.bundle),
        )

    def verify(self, source_digest=None):
        with patch.object(IMPORT, "git_archive_digest", return_value=source_digest or digest(self.contents["source.tar"])):
            IMPORT.verify(self.args)

    def test_exact_inputs_pass(self):
        self.verify()

    def test_altered_installer_and_certificate_are_rejected(self):
        (self.root / self.iso).write_bytes(b"altered installer")
        with self.assertRaisesRegex(ValueError, "approved bytes"):
            self.verify()
        (self.root / self.iso).write_bytes(self.contents[self.iso])
        (self.root / "ci-test-public.pem").write_bytes(b"altered certificate")
        with self.assertRaisesRegex(ValueError, "approved bytes"):
            self.verify()

    def test_wrong_source_commit_bytes_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "approved bytes: source.tar"):
            self.verify(source_digest=digest(b"different Git commit"))

    def test_symlink_and_wrong_path_are_rejected(self):
        replacement = self.root / "not-the-original.iso"
        replacement.write_bytes(self.contents[self.iso])
        self.args.iso = str(replacement)
        with self.assertRaisesRegex(ValueError, "Missing candidate input"):
            self.verify()
        replacement.unlink()
        replacement.symlink_to(self.root / self.iso)
        with self.assertRaisesRegex(ValueError, "Missing candidate input"):
            self.verify()

    def test_windows_exported_source_tar_matches_on_linux(self):
        self.check_export("24", True)

    def test_revision_25_requires_lf_archive(self):
        self.check_export("25", False)

    def check_export(self, revision, windows):
        repo = self.root / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Fixture"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "fixture@example.invalid"], check=True)
        (repo / "README.md").write_bytes(b"first line\nsecond line\n")
        path = repo / "appliance/installer/REVISION"
        path.parent.mkdir(parents=True)
        path.write_bytes(revision.encode() + b"\n")
        subprocess.run(["git", "-C", str(repo), "add", "README.md", "appliance/installer/REVISION"], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-qm", "Fixture"], check=True)
        source = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
        exported = subprocess.check_output(
            ["git", "-C", str(repo), "-c", "core.autocrlf=true", "archive", "--format=tar", source]
        )
        lf = subprocess.check_output(
            ["git", "-C", str(repo), "-c", "core.autocrlf=false", "-c", "core.eol=lf", "archive", "--format=tar", source]
        )
        self.assertNotEqual(digest(lf), digest(exported))
        previous = Path.cwd()
        try:
            os.chdir(repo)
            self.assertEqual(IMPORT.git_archive_digest(source), digest(exported if windows else lf))
        finally:
            os.chdir(previous)


if __name__ == "__main__":
    unittest.main()
