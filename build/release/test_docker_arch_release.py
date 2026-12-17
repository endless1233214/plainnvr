"""Architecture-specific publication must not inherit a multiarchitecture tag."""
import base64
import hashlib
import importlib.util
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


spec = importlib.util.spec_from_file_location(
    "docker_qualification_arch", Path(__file__).with_name("docker-qualification.py")
)
qualification = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qualification)


class ArchitectureReleaseTests(unittest.TestCase):
    def env(self, operation, version="0.1.11"):
        return {
            "OPERATION": operation,
            "VERSION": version,
            "SOURCE": "a" * 40,
            "MANIFEST_DIGEST": "sha256:" + "b" * 64,
            "ARCHIVE_DIGEST": "sha256:" + "c" * 64,
            "QUALIFICATION_RUN": "123",
            "ARTIFACT_ID": "456",
            "GITHUB_REPOSITORY": "fixture/plainnvr",
            "RESTORE_ARTIFACT_ID": "",
            "QUALIFICATION_KIND": "hosted",
            "LOCAL_ATTESTATION_DIGEST": "",
            "PREVIOUS_LATEST": "sha256:" + "d" * 64,
        }

    def verify(self, operation, version="0.1.11"):
        contents = base64.b64encode((version + "\n").encode()).decode()
        with patch.object(qualification, "verify_release_history"), \
             patch.object(qualification, "api", return_value={"content": contents}), \
             patch.object(qualification, "verify_run") as run:
            qualification.verify_inputs(self.env(operation, version))
            return run.call_count

    def test_amd64_tag_uses_full_hosted_qualification(self):
        self.assertEqual(self.verify("publish-amd64"), 1)

    def test_new_version_cannot_write_bare_tag(self):
        with self.assertRaisesRegex(ValueError, "architecture-specific"):
            self.verify("publish-version")

    def test_new_version_cannot_promote_latest(self):
        with self.assertRaisesRegex(ValueError, "architecture-specific"):
            self.verify("promote-latest")

    def test_legacy_version_cannot_use_new_operation(self):
        with self.assertRaisesRegex(ValueError, "starts with"):
            self.verify("publish-amd64", "0.1.10")

    def test_legacy_latest_remains_available(self):
        self.assertEqual(self.verify("promote-latest", "0.1.10"), 0)

    def test_failed_combined_run_is_usable_only_for_qualified_amd64(self):
        source = "a" * 40
        archive = "sha256:" + "b" * 64
        run = {
            "path": qualification.QUALIFIER, "workflow_id": 123, "id": 456,
            "event": "pull_request", "head_sha": source,
            "head_repository": {"full_name": "fixture/plainnvr"},
            "status": "completed", "conclusion": "failure", "run_attempt": 1,
        }
        test_job = {
            "name": "test", "conclusion": "success",
            "started_at": "2026-12-16T00:00:00Z", "completed_at": "2026-12-16T00:10:00Z",
            "steps": [{"name": name, "conclusion": "success"}
                      for name in qualification.REQUIRED_STEPS],
        }
        arm_job = {"name": "arm64", "conclusion": "failure"}
        artifact = {
            "id": 789, "workflow_run": {"id": 456, "head_sha": source},
            "expired": False, "name": f"candidate-linux-amd64-{source}",
            "created_at": "2026-12-16T00:09:00Z", "digest": archive,
        }

        def verify(jobs, allowed):
            def get(path):
                if path.endswith("/runs/456"):
                    return run
                if path.endswith("/workflows/123"):
                    return {"path": qualification.QUALIFIER, "id": 123}
                if "/jobs?" in path:
                    return {"jobs": jobs}
                if path.endswith("/artifacts/789"):
                    return artifact
                raise AssertionError(path)

            qualification.verify_run("fixture/plainnvr", source, "456", "789",
                                     archive, get, allow_amd64_only=allowed)

        verify([test_job, arm_job], True)
        with self.assertRaisesRegex(ValueError, "completed native PR qualification"):
            verify([test_job, arm_job], False)
        with self.assertRaisesRegex(ValueError, "beyond the pending ARM64"):
            verify([test_job, {"name": "arm64", "conclusion": "success"}], True)
        with self.assertRaisesRegex(ValueError, "beyond the pending ARM64"):
            verify([test_job, arm_job, {"name": "other", "conclusion": "failure"}], True)


@unittest.skipIf(os.name == "nt", "Registry fixture requires a POSIX shell")
class ArchitectureRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "skopeo").write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, sys\n"
            "from pathlib import Path\n"
            "args = sys.argv[1:]\n"
            "state = Path(os.environ['FIXTURE_REGISTRY'])\n"
            "tags = json.loads(state.read_text())\n"
            "if args[0] == 'login': sys.stdin.read(); sys.exit(0)\n"
            "tag = args[-1].rsplit(':', 1)[-1]\n"
            "if args[0] == 'inspect':\n"
            "    if tag not in tags: print('manifest unknown', file=sys.stderr); sys.exit(1)\n"
            "    print(tags[tag], end=''); sys.exit(0)\n"
            "if args[0] == 'copy':\n"
            "    tags[tag] = os.environ['FIXTURE_NEW_MANIFEST']\n"
            "    state.write_text(json.dumps(tags)); sys.exit(0)\n"
            "sys.exit(2)\n",
            encoding="utf-8",
        )
        (self.root / "skopeo").chmod(0o755)
        self.state = self.root / "tags.json"
        self.new_manifest = '{"schemaVersion":2,"architecture":"amd64"}'
        self.digest = "sha256:" + hashlib.sha256(self.new_manifest.encode()).hexdigest()
        self.script = self.root / "docker-registry.sh"
        self.script.write_bytes(
            Path(__file__).with_name("docker-registry.sh").read_bytes().replace(b"\r\n", b"\n")
        )

    def run_registry(self, tags):
        self.state.write_text(json.dumps(tags), encoding="utf-8")
        env = dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ["PATH"],
                   FIXTURE_REGISTRY=str(self.state), FIXTURE_NEW_MANIFEST=self.new_manifest,
                   GH_TOKEN="fixture", OWNER="fixture", IMAGE="ghcr.io/fixture/plainnvr",
                   OPERATION="publish-amd64", VERSION="0.1.11", MANIFEST_DIGEST=self.digest)
        result = subprocess.run(["bash", str(self.script)], cwd=self.root, env=env,
                                capture_output=True, text=True)
        return result, json.loads(self.state.read_text())

    def test_writes_only_architecture_tag(self):
        before = {"0.1.11": '{"index":"existing"}', "latest": '{"index":"current"}'}
        result, after = self.run_registry(before)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(after["0.1.11-amd64"], self.new_manifest)
        self.assertEqual({key: after[key] for key in before}, before)

    def test_different_existing_architecture_tag_fails_closed(self):
        before = {"0.1.11-amd64": '{"manifest":"other"}', "latest": '{"index":"current"}'}
        result, after = self.run_registry(before)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(after, before)

    def test_missing_latest_fails_before_a_registry_write(self):
        result, after = self.run_registry({})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(after, {})


if __name__ == "__main__":
    unittest.main()
