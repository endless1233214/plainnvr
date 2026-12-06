"""Verify the trusted native qualification and prepare an exact OCI manifest for copying."""
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

QUALIFIER = ".github/workflows/docker-image.yml"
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


def verify_run(repo, source, run_id, artifact_id, archive_digest, get=api):
    actions = f"repos/{repo}/actions"
    workflow = get(f"{actions}/workflows/{QUALIFIER.rsplit('/', 1)[-1]}")
    run = get(f"{actions}/runs/{run_id}")
    require(
        workflow["path"] == run["path"] == QUALIFIER and run["workflow_id"] == workflow["id"]
        and run["event"] == "pull_request" and run["head_sha"] == source
        and run["head_repository"]["full_name"] == repo and run["conclusion"] == "success",
        "Expected a successful native PR qualification for the reviewed source",
    )
    attempt = run["run_attempt"]
    jobs = get(f"{actions}/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")["jobs"]
    matches = [job for job in jobs if job["name"] == "test"]
    require(len(matches) == 1 and matches[0]["conclusion"] == "success", "Native qualification job did not pass")
    checked = {step["name"] for step in matches[0]["steps"] if step["conclusion"] == "success"}
    require(REQUIRED_STEPS <= checked, "A required qualification step was skipped or unsuccessful")

    # A rerun may keep earlier artifacts. Restrict the selected artifact to its successful test attempt.
    artifact = get(f"{actions}/artifacts/{artifact_id}")
    require(
        str(artifact["workflow_run"]["id"]) == run_id and not artifact["expired"]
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
    require(re.fullmatch(r"sha256:[a-f0-9]{64}", manifest), "Invalid OCI manifest digest")
    require(env["OPERATION"] in ("publish-version", "promote-latest"), "Invalid operation")
    release = api(f"repos/{repo}/contents/VERSION?ref={source}")
    require(base64.b64decode(release["content"]).decode().strip() == version, "Source VERSION does not match")
    if env["OPERATION"] == "promote-latest":
        require(re.fullmatch(r"sha256:[a-f0-9]{64}", env["PREVIOUS_LATEST"]), "Enter the current latest digest")
        return

    require(run_id.isdecimal() and artifact_id.isdecimal(), "Invalid qualification run or artifact ID")
    require(re.fullmatch(r"sha256:[a-f0-9]{64}", archive), "Invalid qualification archive digest")
    verify_run(repo, source, run_id, artifact_id, archive)


def prepare(env):
    repo, artifact_id = env["GITHUB_REPOSITORY"], env["ARTIFACT_ID"]
    with Path("candidate.zip").open("xb") as archive:
        subprocess.run(["gh", "api", f"repos/{repo}/actions/artifacts/{artifact_id}/zip"],
                       stdout=archive, check=True)
    require(file_digest(Path("candidate.zip")) == env["ARCHIVE_DIGEST"], "Qualification archive SHA-256 mismatch")
    with zipfile.ZipFile("candidate.zip") as archive:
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
    except (ValueError, KeyError, OSError, tarfile.TarError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"Docker release rejected: {exc}") from exc
