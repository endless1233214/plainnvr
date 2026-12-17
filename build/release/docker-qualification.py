"""Verify the trusted native qualification and prepare an exact OCI manifest for copying."""
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from urllib.parse import quote
import tarfile
import zipfile
from pathlib import Path

LEGACY_QUALIFIER = ".github/workflows/docker-image.yml"
LEGACY_WORKFLOW_ID = 268032432
QUALIFIER = ".github/workflows/docker-qualification-ci.yml"
RESTORE_DIR = Path("restored-qualification")
HEX_DIGEST = r"sha256:[a-f0-9]{64}"
REQUIRED_STEPS = {
    "Check out source", "Run Python tests", "Run JavaScript tests",
    "Build and test release runtime", "Verify candidate identity and bundled versions",
    "Scan the image", "Smoke-test live view, recording, playback and seeking",
    "Save candidate and validation evidence",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", path]))


def digest(data):
    return "sha256:" + hashlib.sha256(data).hexdigest()


def file_digest(path):
    with path.open("rb") as stream:
        return "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()


def verify_run(repo, source, run_id, artifact_id, archive_digest, get=api,
               allow_amd64_only=False):
    actions = f"repos/{repo}/actions"
    run = get(f"{actions}/runs/{run_id}")
    qualifier = run["path"]
    require(qualifier in (LEGACY_QUALIFIER, QUALIFIER), "Unknown qualification workflow")
    workflow = get(f"{actions}/workflows/{run['workflow_id']}")
    require(
        workflow["path"] == qualifier and run["workflow_id"] == workflow["id"]
        and str(run["id"]) == run_id
        and (qualifier != LEGACY_QUALIFIER or workflow["id"] == LEGACY_WORKFLOW_ID)
        and run["event"] == "pull_request" and run["head_sha"] == source
        and run["head_repository"]["full_name"] == repo and run["status"] == "completed"
        and run["conclusion"] in (("success", "failure") if allow_amd64_only else ("success",)),
        "Expected a completed native PR qualification for the reviewed source",
    )
    attempt = run["run_attempt"]
    jobs = get(f"{actions}/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")["jobs"]
    if run["conclusion"] == "failure":
        # An AMD64-only publication may use a fully successful AMD64 job from
        # the combined run only when ARM64 is the sole failed job.
        require(allow_amd64_only and qualifier == QUALIFIER
                and len(jobs) == 2 and {job["name"] for job in jobs} == {"test", "arm64"}
                and next(job for job in jobs if job["name"] == "arm64")["conclusion"] == "failure",
                "Combined run failed for reasons beyond the pending ARM64 job")
    matches = [job for job in jobs if job["name"] == "test"]
    require(len(matches) == 1 and matches[0]["conclusion"] == "success", "Native qualification job did not pass")
    checked = {step["name"] for step in matches[0]["steps"] if step["conclusion"] == "success"}
    require(REQUIRED_STEPS <= checked, "A required qualification step was skipped or unsuccessful")

    # A rerun may keep earlier artifacts. Restrict the selected artifact to its successful test attempt.
    artifact = get(f"{actions}/artifacts/{artifact_id}")
    require(
        str(artifact["id"]) == artifact_id and str(artifact["workflow_run"]["id"]) == run_id
        and artifact["workflow_run"]["head_sha"] == source and not artifact["expired"]
        and artifact["name"] == f"candidate-linux-amd64-{source}"
        and matches[0]["started_at"] <= artifact["created_at"] <= matches[0]["completed_at"]
        and artifact["digest"] == archive_digest,
        "Archive did not come from the verified qualification attempt or its digest differs",
    )


def prepare_layout(archive_path, layout, source, manifest_digest):
    layout.mkdir()
    with tarfile.open(archive_path, "r:") as archive:
        def read_json(name):
            stream = archive.extractfile(name)
            require(stream is not None, f"Missing OCI archive member {name}")
            with stream:
                return json.load(stream)

        def copy_blob(descriptor):
            sha = descriptor["digest"]
            require(re.fullmatch(r"sha256:[a-f0-9]{64}", sha), "Invalid OCI descriptor digest")
            relative = Path("blobs", "sha256", sha.removeprefix("sha256:"))
            target = layout / relative
            target.parent.mkdir(exist_ok=True, parents=True)
            if not target.exists():
                member = archive.getmember(relative.as_posix())
                require(member.isfile() and member.size == descriptor["size"], f"Invalid blob {sha}")
                with archive.extractfile(member) as infile, target.open("xb") as outfile:
                    shutil.copyfileobj(infile, outfile)
            require(file_digest(target) == sha, f"OCI blob digest mismatch for {sha}")
            return target

        def select(index):
            for descriptor in index["manifests"]:
                media_type = descriptor["mediaType"]
                if media_type == "application/vnd.oci.image.index.v1+json":
                    child = select(json.loads(copy_blob(descriptor).read_bytes()))
                    if child:
                        return child
                if media_type == "application/vnd.oci.image.manifest.v1+json" and descriptor["digest"] == manifest_digest:
                    return descriptor
            return None

        descriptor = select(read_json("index.json"))
        require(descriptor is not None, "Approved manifest is not present in the qualified OCI index")
        manifest = json.loads(copy_blob(descriptor).read_bytes())
        config = json.loads(copy_blob(manifest["config"]).read_bytes())
        require(
            (config["os"], config["architecture"]) == ("linux", "amd64")
            and config["config"]["Labels"]["org.opencontainers.image.revision"] == source,
            "OCI config does not identify the qualified Linux/amd64 source",
        )
        for layer in manifest["layers"]:
            copy_blob(layer)

    descriptor["annotations"] = {"org.opencontainers.image.ref.name": "qualified"}
    (layout / "index.json").write_text(json.dumps({"schemaVersion": 2, "manifests": [descriptor]}))
    (layout / "oci-layout").write_text('{"imageLayoutVersion":"1.0.0"}')


def verify_release_history(env, get=api):
    repo = env["GITHUB_REPOSITORY"]
    branch = env["DEFAULT_BRANCH"]
    source = env["SOURCE"]
    dispatch = env["GITHUB_SHA"]
    require(env["GITHUB_REF"] == f"refs/heads/{branch}", "Dispatch must use the default release branch")
    require(re.fullmatch(r"[a-f0-9]{40}", dispatch), "Invalid release controls checkout")
    branch_info = get(f"repos/{repo}/branches/{quote(branch, safe='')}")
    require(branch_info["protected"] and branch_info["commit"]["sha"] == dispatch,
            "Release controls must run from the current protected default-branch head")
    history = get(f"repos/{repo}/compare/{source}...{dispatch}")
    require(history["status"] in ("ahead", "identical") and history["merge_base_commit"]["sha"] == source,
            "Exact qualified source must be integrated into the protected release history")
    legacy = f"repos/{repo}/actions/workflows/{LEGACY_WORKFLOW_ID}"
    old = get(legacy)
    require(old["id"] == LEGACY_WORKFLOW_ID and old["path"] == LEGACY_QUALIFIER
            and old["state"] in ("disabled_manually", "deleted")
            and not Path(LEGACY_QUALIFIER).exists(),
            "The legacy Docker publication workflow must be disabled or deleted and absent from release history")
    for status in ("queued", "in_progress", "requested", "waiting", "pending"):
        require(get(f"{legacy}/runs?status={status}&per_page=1")["total_count"] == 0,
                f"Legacy Docker publication workflow still has a {status} run")


def restore_receipt(env):
    manifest = env["MANIFEST_DIGEST"]
    receipt_path = Path("build/release/docker-receipts") / (manifest.removeprefix("sha256:") + ".json")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    expected = {"version": env["VERSION"], "source": env["SOURCE"], "manifest_digest": manifest,
                "run_id": env["QUALIFICATION_RUN"], "artifact_id": env["ARTIFACT_ID"],
                "archive_digest": env["ARCHIVE_DIGEST"]}
    require(all(receipt.get(key) == value for key, value in expected.items()) and
            re.fullmatch(HEX_DIGEST, receipt.get("metadata_digest", "")),
            "Protected-branch restoration receipt does not identify these exact qualification inputs")
    return receipt


def verify_restored(env, directory):
    receipt = restore_receipt(env)
    metadata_path = directory / "qualification-metadata.json"
    archive_path = directory / "archive.zip"
    require(file_digest(metadata_path) == receipt["metadata_digest"], "Restored qualification metadata SHA-256 mismatch")
    require(file_digest(archive_path) == receipt["archive_digest"], "Restored original ZIP SHA-256 mismatch")
    snapshot = json.loads(metadata_path.read_text(encoding="utf-8"))
    repo = env["GITHUB_REPOSITORY"]
    actions = f"repos/{repo}/actions"
    run_id, artifact_id = receipt["run_id"], receipt["artifact_id"]
    workflow_id = snapshot["run"]["workflow_id"]
    attempt = snapshot["run"]["run_attempt"]
    endpoints = {
        f"{actions}/workflows/{workflow_id}": snapshot["workflow"],
        f"{actions}/runs/{run_id}": snapshot["run"],
        f"{actions}/runs/{run_id}/attempts/{attempt}/jobs?per_page=100": snapshot["jobs"],
        f"{actions}/artifacts/{artifact_id}": snapshot["artifact"],
    }
    verify_run(repo, receipt["source"], run_id, artifact_id, receipt["archive_digest"],
               endpoints.__getitem__, allow_amd64_only=env["OPERATION"] == "publish-amd64")
    return archive_path


def verify_inputs(env):
    version = env["VERSION"]
    source = env["SOURCE"]
    manifest = env["MANIFEST_DIGEST"]
    archive = env["ARCHIVE_DIGEST"]
    run_id = env["QUALIFICATION_RUN"]
    artifact_id = env["ARTIFACT_ID"]
    repo = env["GITHUB_REPOSITORY"]
    require(re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", version), "Invalid version")
    require(re.fullmatch(r"[a-f0-9]{40}", source), "Invalid source commit")
    require(re.fullmatch(HEX_DIGEST, manifest), "Invalid OCI manifest digest")
    require(env["OPERATION"] in ("publish-version", "publish-amd64", "promote-latest"), "Invalid operation")
    parts = tuple(int(part) for part in version.split("."))
    if parts >= (0, 1, 11):
        require(env["OPERATION"] == "publish-amd64",
                "Docker 0.1.11 and later require architecture-specific publication controls")
    else:
        require(env["OPERATION"] != "publish-amd64",
                "Architecture-specific publication starts with Docker 0.1.11")
    verify_release_history(env)
    release = api(f"repos/{repo}/contents/VERSION?ref={source}")
    require(base64.b64decode(release["content"]).decode().strip() == version, "Source VERSION does not match")
    if env["OPERATION"] == "promote-latest":
        require(not env["RESTORE_ARTIFACT_ID"], "Restoration is only available for version publication")
        require(re.fullmatch(HEX_DIGEST, env["PREVIOUS_LATEST"]), "Enter the current latest digest")
        return

    require(re.fullmatch(HEX_DIGEST, archive), "Invalid qualification archive digest")
    if env["QUALIFICATION_KIND"] == "local-signed":
        require(not run_id and not artifact_id and not env["RESTORE_ARTIFACT_ID"],
                "Local qualification cannot claim a hosted run or restore receipt")
        require(re.fullmatch(HEX_DIGEST, env["LOCAL_ATTESTATION_DIGEST"]), "Invalid local attestation digest")
        subprocess.run([sys.executable, "build/release/docker-local-qualification.py", "verify"], check=True)
        return
    require(env["QUALIFICATION_KIND"] == "hosted", "Unknown qualification type")
    require(re.fullmatch(r"[0-9]+", run_id) and re.fullmatch(r"[0-9]+", artifact_id), "Invalid qualification run or artifact ID")
    if env["RESTORE_ARTIFACT_ID"]:
        require(re.fullmatch(r"[0-9]+", env["RESTORE_ARTIFACT_ID"]), "Invalid restore transfer artifact ID")
        restore_receipt(env)
    else:
        verify_run(repo, source, run_id, artifact_id, archive,
                   allow_amd64_only=env["OPERATION"] == "publish-amd64")


def extract_transfer(transfer, directory):
    directory.mkdir()
    with zipfile.ZipFile(transfer) as wrapper:
        expected = {"archive.zip", "qualification-metadata.json"}
        members = wrapper.infolist()
        require(len(members) == len(expected) and {item.filename for item in members} == expected
                and all(not item.is_dir() for item in members), "Unexpected restore transfer ZIP members")
        for item in members:
            with wrapper.open(item) as infile, (directory / item.filename).open("xb") as outfile:
                shutil.copyfileobj(infile, outfile)


def download_transfer(env):
    repo = env["RESTORE_REPOSITORY"]
    require(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo)
            and repo.lower() != env["GITHUB_REPOSITORY"].lower(), "Configure a separate private restore repository")
    artifact_id = env["RESTORE_ARTIFACT_ID"]
    require(re.fullmatch(r"[0-9]+", artifact_id), "Invalid restore transfer artifact ID")
    token = env["RESTORE_READ_TOKEN"]
    require(token, "A read-only token for the private restore repository is required")
    private_env = {**env, "GH_TOKEN": token}
    repo_info = json.loads(subprocess.check_output(["gh", "api", f"repos/{repo}"], env=private_env))
    require(repo_info["private"], "Restore transfer repository must be private")
    endpoint = f"repos/{repo}/actions/artifacts/{artifact_id}"
    artifact = json.loads(subprocess.check_output(["gh", "api", endpoint], env=private_env))
    require(str(artifact["id"]) == artifact_id and not artifact["expired"]
            and re.fullmatch(HEX_DIGEST, artifact["digest"]), "Restore transfer artifact is invalid or expired")
    transfer = Path("restore-transfer.zip")
    with transfer.open("xb") as archive:
        subprocess.run(["gh", "api", f"{endpoint}/zip"], stdout=archive, env=private_env, check=True)
    require(file_digest(transfer) == artifact["digest"], "Restore transfer digest mismatch")
    extract_transfer(transfer, RESTORE_DIR)


def prepare(env):
    if env["QUALIFICATION_KIND"] == "local-signed":
        record = json.loads((Path("build/release/docker-local-evidence") /
                             f"{env['MANIFEST_DIGEST'][7:]}.json").read_bytes())
        local_env = {**env, "LOCAL_EVIDENCE_ZIP_DIGEST": record["evidence_zip_sha256"]}
        directory = Path("private-docker-stage")
        directory.mkdir()
        subprocess.run(["bash", "build/release/private-docker-stage.sh", str(directory)],
                       check=True, env=local_env)
        original = directory / "image.tar"
        subprocess.run([sys.executable, "build/release/docker-local-qualification.py",
                        "verify-private", str(original), str(directory / "evidence.zip")], check=True)
        prepare_layout(original, Path("qualified-oci"), env["SOURCE"], env["MANIFEST_DIGEST"])
        return
    if env["RESTORE_ARTIFACT_ID"]:
        download_transfer(env)
        original = verify_restored(env, RESTORE_DIR)
    else:
        repo, artifact_id = env["GITHUB_REPOSITORY"], env["ARTIFACT_ID"]
        original = Path("candidate.zip")
        with original.open("xb") as archive:
            subprocess.run(["gh", "api", f"repos/{repo}/actions/artifacts/{artifact_id}/zip"],
                           stdout=archive, check=True)
        require(file_digest(original) == env["ARCHIVE_DIGEST"], "Qualification archive SHA-256 mismatch")
    with zipfile.ZipFile(original) as archive:
        members = [item for item in archive.infolist() if item.filename == "plainnvr-image.tar"]
        require(len(members) == 1 and not members[0].is_dir(), "Expected one saved image tar")
        with archive.open(members[0]) as src, Path("image.tar").open("xb") as dst:
            shutil.copyfileobj(src, dst)
    prepare_layout(Path("image.tar"), Path("qualified-oci"), env["SOURCE"], env["MANIFEST_DIGEST"])


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["verify"]:
            verify_inputs(os.environ)
        elif sys.argv[1:] == ["prepare"]:
            prepare(os.environ)
        else:
            raise ValueError("Expected verify or prepare")
    except (ValueError, KeyError, OSError, TypeError, tarfile.TarError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Docker release rejected: {exc}") from exc
