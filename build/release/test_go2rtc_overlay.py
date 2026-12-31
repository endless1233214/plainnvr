import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OVERLAY = ROOT / 'build/go2rtc'
spec = importlib.util.spec_from_file_location('check_overlay', OVERLAY / 'check-overlay.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)

class OverlayTests(unittest.TestCase):
    def fixture(self, mod=None, sums=None):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name)
        (path / 'go.mod').write_text(mod if mod is not None else (OVERLAY / 'go.mod').read_text())
        (path / 'go.sum').write_text(sums if sums is not None else (OVERLAY / 'go.sum').read_text())
        return path

    def test_current_overlay(self):
        check.validate(OVERLAY)

    def test_actual_empty_dependabot_shape_is_rejected(self):
        path = self.fixture('module github.com/AlexxIT/go2rtc\n\ngo 1.26.0\n', '')
        with self.assertRaisesRegex(ValueError, 'missing locked dependencies'):
            check.validate(path)

    def test_vulnerable_expr_is_rejected(self):
        mod = (OVERLAY / 'go.mod').read_text().replace('expr v1.18.2', 'expr v1.18.1')
        with self.assertRaisesRegex(ValueError, 'CVE-2026-160397'):
            check.validate(self.fixture(mod))

    def test_missing_new_checksum_is_rejected(self):
        sums = '\n'.join(line for line in (OVERLAY / 'go.sum').read_text().splitlines()
                         if not line.startswith('github.com/expr-lang/expr v1.18.2 h1:'))
        with self.assertRaisesRegex(ValueError, 'missing checksum'):
            check.validate(self.fixture(sums=sums))

    def test_local_replacement_cannot_bypass_review(self):
        mod = (OVERLAY / 'go.mod').read_text() + '\nreplace github.com/expr-lang/expr => /tmp/old-expr\n'
        with self.assertRaisesRegex(ValueError, 'replacement/exclusion'):
            check.validate(self.fixture(mod))
