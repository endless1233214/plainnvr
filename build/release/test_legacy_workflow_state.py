"""Keep publication closed when historical automatic Docker publishing can run."""
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch


spec = importlib.util.spec_from_file_location(
    "docker_qualification", Path(__file__).with_name("docker-qualification.py")
)
qualification = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qualification)


class LegacyWorkflowStateTests(unittest.TestCase):
    def setUp(self):
        self.source = "b" * 40
        self.head = "a" * 40
        self.env = {
            "GITHUB_REPOSITORY": "fixture/plainnvr",
            "DEFAULT_BRANCH": "main",
            "SOURCE": self.source,
            "GITHUB_SHA": self.head,
            "GITHUB_REF": "refs/heads/main",
        }

    def verify(self, state, running=0):
        def get(path):
            if path.endswith("branches/main"):
                return {"protected": True, "commit": {"sha": self.head}}
            if "/compare/" in path:
                return {"status": "ahead", "merge_base_commit": {"sha": self.source}}
            if "/runs?status=" in path:
                return {"total_count": running}
            if path.endswith("/workflows/268032432"):
                return {"id": 268032432, "path": qualification.LEGACY_QUALIFIER, "state": state}
            raise AssertionError(path)

        qualification.verify_release_history(self.env, get)

    def test_deleted_workflow_is_safe_when_file_is_absent(self):
        self.verify("deleted")

    def test_manually_disabled_workflow_is_safe_when_file_is_absent(self):
        self.verify("disabled_manually")

    def test_active_workflow_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "legacy Docker publication workflow"):
            self.verify("active")

    def test_reintroduced_workflow_file_is_rejected(self):
        with patch.object(qualification.Path, "exists", return_value=True):
            with self.assertRaisesRegex(ValueError, "legacy Docker publication workflow"):
                self.verify("deleted")

    def test_running_legacy_job_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "still has a queued run"):
            self.verify("deleted", running=1)


if __name__ == "__main__":
    unittest.main()
