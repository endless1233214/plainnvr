"""Require a current protected-branch security decision for exact release bytes."""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

DIGEST = r"sha256:[a-f0-9]{64}"
ADVISORY = r"(?:CVE-[0-9]{4}-[0-9]{4,}|GHSA(?:-[a-z0-9]{4}){3}|GO-[0-9]{4}-[0-9]+)"
MAX_AGE = timedelta(days=7)
COVERAGE = {
    "docker": {"alpine", "cpython", "expat", "ffmpeg", "go", "go2rtc", "openssl"},
    "os": {"debian-runtime", "installer", "kernel", "openssh", "xwayland", "expat", "ffmpeg", "go", "go2rtc"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_review(kind, env, root=Path("build/release/security-reviews"), now=None):
    if kind == "docker":
        identities = {"manifest": env["MANIFEST_DIGEST"]}
        primary = "manifest"
    else:
        identities = {"installer": "sha256:" + env["ISO_SHA256"], "bundle": "sha256:" + env["BUNDLE_SHA256"]}
        primary = "bundle"
    require(all(re.fullmatch(DIGEST, value) for value in identities.values()), "Invalid security review artifact identity")
    path = root / (identities[primary].removeprefix("sha256:") + ".json")
    review = json.loads(path.read_text(encoding="utf-8"))
    expected = {"product": kind, "version": env["VERSION"], "source_commit": env["SOURCE"],
                "artifacts": identities, "reviewer": env["GITHUB_REPOSITORY_OWNER"]}
    require(all(review.get(key) == value for key, value in expected.items()),
            "Security review does not match the owner, source, version and exact artifact bytes")
    reviewed = datetime.fromisoformat(review["reviewed_at"])
    now = now or datetime.now(timezone.utc)
    require(reviewed.utcoffset() is not None and timedelta(0) <= now - reviewed <= MAX_AGE,
            "Security review must be current, within seven days, and timestamped")
    require(re.fullmatch(DIGEST, review["evidence_sha256"]) and review["evidence_ref"].startswith("https://"),
            "Security review requires immutable scan and advisory evidence")
    checks = review["checks"]
    require(isinstance(checks, dict) and COVERAGE[kind] <= checks.keys()
            and all(isinstance(ref, str) and ref.strip() for ref in checks.values()),
            "Missing required security coverage")
    findings = review["findings"]
    require(isinstance(findings, list), "Findings must be an explicit reviewed list")
    seen = set()
    for finding in findings:
        advisory = finding["id"]
        require(re.fullmatch(ADVISORY, advisory) and advisory not in seen,
                "Invalid or duplicate advisory ID for this artifact")
        seen.add(advisory)
        require(finding["status"] in {"fixed", "not-applicable", "owner-accepted-unresolved"},
                f"{advisory} has an applicable finding without clearance")
        require(finding["basis"].strip() and finding["evidence"].startswith("https://"),
                f"{advisory} is missing review evidence")
        if finding["status"] == "owner-accepted-unresolved":
            require(finding["mitigation"].strip() and finding["accepted_by"] == expected["reviewer"],
                    f"{advisory} needs an explicit owner disposition and mitigation")
    require("CVE-2025-25468" in seen, "FFmpeg CVE-2025-25468 needs an explicit disposition")
    return review


if __name__ == "__main__":
    try:
        product, = sys.argv[1:]
        read_review(product, os.environ)
    except (KeyError, TypeError, ValueError, OSError, AttributeError) as error:
        raise SystemExit(f"Security review rejected: {error}") from error
    print("Current exact-artifact security review verified.")