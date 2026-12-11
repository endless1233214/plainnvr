#!/usr/bin/env python3
"""Verify the protected Actions qualification run and its exact input artifact."""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import zipfile


from vm_qualification import CASES, SIGNATURE_STEPS, SIGNERS_PATH, SOURCE_STEP, identity, verify_attestation


WORKFLOW = ".github/workflows/qualify-os-release.yml"
BASE_CHECKS = (SOURCE_STEP, *CASES)
POLICY = {
    "sign": ("Qualify OS candidate", BASE_CHECKS + (SIGNATURE_STEPS["sign"],)),
    "publish": ("Qualify signed OS artifacts", BASE_CHECKS + (SIGNATURE_STEPS["publish"],)),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_api(path, *, binary=False):
    data = subprocess.check_output(["gh", "api", path])
    return data if binary else json.loads(data)


def verify(e, api=read_api, signers=SIGNERS_PATH):
    repo = e["GITHUB_REPOSITORY"]
    control_sha = e["GITHUB_SHA"]
    default_branch = e["DEFAULT_BRANCH"]
    source = e["SOURCE"]
    stage = e["STAGE"]
    version = e["VERSION"]
    run_id = e["QUALIFICATION_RUN"]
    artifact_id = e["ARTIFACT_ID"]
    job_name, checks = POLICY[stage]
    require(re.fullmatch(r"[0-9]+", run_id) and re.fullmatch(r"[0-9]+", artifact_id), "Invalid run or artifact ID")
    require(re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", version), "Invalid OS version")
    require(re.fullmatch(r"[0-9a-f]{40}", source), "Invalid source commit")
    for name in ("ARCHIVE_SHA256", "ISO_SHA256", "BUNDLE_SHA256"):
        require(re.fullmatch(r"[0-9a-f]{64}", e[name]), f"Invalid {name}")
    prefix = f"repos/{repo}/actions"
    workflow = api(f"{prefix}/workflows/{WORKFLOW.rsplit('/', 1)[-1]}")
    require(workflow["path"] == WORKFLOW and workflow["state"] == "active", "Unexpected or disabled qualification workflow")
    run = api(f"{prefix}/runs/{run_id}")
    require(
        run["workflow_id"] == workflow["id"] and run["path"] == WORKFLOW
        and run["event"] == "workflow_dispatch" and run["head_branch"] == default_branch
        and run["head_repository"]["full_name"] == repo,
        "Run did not come from the reviewed qualification workflow on the protected default branch",
    )
    qualification_sha = run["head_sha"]
    if qualification_sha != control_sha:
        require(re.fullmatch(r"[a-f0-9]{40}", qualification_sha), "Invalid qualification commit")
        history = api(f"repos/{repo}/compare/{qualification_sha}...{control_sha}")
        files = history["files"]
        require(history["status"] == "ahead" and history["merge_base_commit"]["sha"] == qualification_sha
                and 0 < len(files) < 300
                and all(row["status"] != "renamed" and row["filename"].startswith("build/release/security-reviews/")
                        for row in files),
                "Run did not come from the reviewed qualification workflow at this control revision")
    require(run["status"] == "completed" and run["conclusion"] == "success", "Qualification run did not pass")
    attempt = run["run_attempt"]
    jobs = api(f"{prefix}/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")
    matched = [job for job in jobs["jobs"] if job["name"] == job_name]
    require(len(matched) == 1 and matched[0]["conclusion"] == "success", "Expected qualification job did not pass")
    steps = matched[0]["steps"]
    require(
        all(sum(step["name"] == name and step["conclusion"] == "success" for step in steps) == 1 for name in checks),
        "A required qualification test was absent, skipped, or unsuccessful",
    )
    if stage == "sign":
        artifact = api(f"{prefix}/artifacts/{artifact_id}")
        require(not artifact["expired"] and artifact["digest"] == "sha256:" + e["ARCHIVE_SHA256"],
                "The input artifact's archive digest does not match the approved digest")
    else:
        signing_path = ".github/workflows/os-qualified-release.yml"
        signing = api(f"{prefix}/runs/{artifact_id}")
        require(signing.get("path") == signing_path and signing.get("event") == "workflow_dispatch"
                and signing.get("head_branch") == default_branch and signing.get("conclusion") == "success"
                and signing.get("head_repository", {}).get("full_name") == repo,
                "Private archive did not originate from a successful protected OS release run")
        signing_jobs = api(f"{prefix}/runs/{artifact_id}/attempts/{signing['run_attempt']}/jobs?per_page=100")
        require(any(job["name"] == "sign" and job["conclusion"] == "success"
                    and any(step["name"] == "Stage exact signed bytes in the private release vault"
                            and step["conclusion"] == "success" for step in job["steps"])
                    for job in signing_jobs["jobs"]), "Private staging did not pass")

    expected_name = f"plainnvr-os-{version}-{stage}-evidence-attempt-{attempt}"
    candidates = api(f"{prefix}/runs/{run_id}/artifacts?per_page=100")["artifacts"]
    matched = [item for item in candidates if item["name"] == expected_name and not item["expired"]]
    require(len(matched) == 1, "Missing or ambiguous qualification evidence for this run attempt")
    evidence = matched[0]
    require(0 < evidence["size_in_bytes"] <= 1024 * 1024, "Invalid qualification evidence archive size")
    raw = api(f"{prefix}/artifacts/{evidence['id']}/zip", binary=True)
    require("sha256:" + hashlib.sha256(raw).hexdigest() == evidence["digest"], "Qualification evidence archive digest mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        limits = {"qualification.json": 65536, "vm-manifest.json": 16384, "vm-manifest.json.sig": 4096}
        files = archive.infolist()
        require(len(files) == len(limits) and {row.filename for row in files} == limits.keys(),
                "Missing or ambiguous signed VM evidence archive")
        require(all(0 < row.file_size <= limits[row.filename] for row in files), "Oversized VM evidence member")
        report = json.loads(archive.read("qualification.json"))
        manifest = archive.read("vm-manifest.json")
        expected_identity = identity(e)
        verified = verify_attestation(manifest, archive.read("vm-manifest.json.sig"), expected_identity, signers)
    require(isinstance(report, dict), "Qualification receipt must be a JSON object")
    expected = dict(expected_identity, result="pass", run_id=int(run_id), run_attempt=attempt,
                    vm_manifest_sha256=hashlib.sha256(manifest).hexdigest(),
                    private_evidence_archive_sha256=verified["private_evidence_archive_sha256"])
    require(all(report.get(key) == value for key, value in expected.items()), "Qualification evidence identifies different inputs")
    require(report.get("tests") == {name: "pass" for name in checks}, "Incomplete or unsuccessful qualification test evidence")


if __name__ == "__main__":
    try:
        verify(os.environ)
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError, zipfile.BadZipFile) as error:
        print(f"Qualification rejected: {error}", file=sys.stderr)
        raise SystemExit(1)
