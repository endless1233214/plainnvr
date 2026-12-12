"""Require a current protected-branch security decision for exact release bytes."""
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

DIGEST = r"sha256:[a-f0-9]{64}"
ADVISORY = r"(?:CVE-[0-9]{4}-[0-9]{4,}|GHSA(?:-[a-z0-9]{4}){3}|GO-[0-9]{4}-[0-9]+)"
EVIDENCE_FILE = r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}"
MAX_AGE = timedelta(days=7)
COVERAGE = {
    "docker": {"alpine", "cpython", "expat", "ffmpeg", "go", "go2rtc", "openssl"},
    "os": {"debian-runtime", "installer", "xorg-runtime", "xorg-installer", "kernel", "openssh", "xwayland",
           "expat", "ffmpeg", "go", "go2rtc"},
}
SHARED_FINDINGS = {
    "CVE-2025-25468", "CVE-2025-25469", "CVE-2026-144456", "CVE-2026-145314", "CVE-2026-113351", "CVE-2026-115506", "CVE-2026-117610", "CVE-2026-118370",
    "CVE-2026-137951", "CVE-2026-137992", "CVE-2026-139881", "CVE-2026-141595", "CVE-2026-141596",
    "GHSA-4xp7-86rr-9758", "GO-2026-6278",
    "CVE-2026-97044", "CVE-2026-97047", "CVE-2026-97048", "CVE-2026-97049", "CVE-2026-97050", "CVE-2026-97053",
}
REQUIRED = {
    "docker": SHARED_FINDINGS | {"CVE-2026-103995", "CVE-2026-114583", "CVE-2026-115557", "CVE-2026-116566"},
    "os": SHARED_FINDINGS | {
        "CVE-2026-78807", "CVE-2026-139281", "CVE-2026-60001", "CVE-2026-60002", "CVE-2026-109091", "CVE-2026-109092",
        "CVE-2026-109093", "CVE-2026-109094", "CVE-2026-109095", "CVE-2026-109096", "CVE-2026-109903",
        "CVE-2026-109904", "CVE-2026-109908", "CVE-2026-109909", "CVE-2026-109920", "CVE-2026-59679",
        "CVE-2026-44950", "CVE-2026-88806", "CVE-2026-88807", "CVE-2026-143060", "CVE-2026-143150",
        "CVE-2026-99272", "CVE-2026-99275", "CVE-2026-99379", "CVE-2026-99384", "CVE-2026-99387", "CVE-2026-99426",
        "CVE-2026-88812", "CVE-2026-93515", "CVE-2026-93516", "CVE-2026-93517", "CVE-2026-93518",
        "CVE-2026-93519", "CVE-2026-93520", "CVE-2026-93521", "CVE-2026-93522", "CVE-2026-93523",
        "CVE-2026-93524", "CVE-2026-93536", "CVE-2026-93541", "CVE-2026-93542", "CVE-2026-93543",
        "CVE-2026-93544", "CVE-2026-93545", "CVE-2026-94281", "CVE-2026-94282", "CVE-2026-94283",
        "CVE-2026-94284", "CVE-2026-94285", "CVE-2026-94286", "CVE-2026-94287", "CVE-2026-109088",
        "CVE-2026-109089", "CVE-2026-109090", "CVE-2026-4367",
        "CVE-2026-136524",
    },
}
ALIASES = {"GHSA-w67g-5rqw-f597": "GO-2026-6278"}
DISPOSITIONS = {
    "confirmed-applicable": "fixed",
    "not-applicable": "not-applicable",
    "uncertain-attribution": "separate-owner-decision",
}
UNCERTAIN_ATTRIBUTION = {"CVE-2025-25468"}
OS_CONDITIONAL_DECISION = "CVE-2026-136524"
OS_CONDITIONAL_SOURCE = "2a3939ab92239379415d0dad3a9a25d9baa4708c"
OS_CONDITIONAL_INSTALLER = "sha256:74a2bc06e215b3d12effc336277af123bd8a9b325ca4ff44a18a153014fa3485"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def file_digest(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size > 0,
            f"Missing, empty or indirect evidence file: {path.name}")
    with path.open("rb") as evidence:
        return "sha256:" + hashlib.file_digest(evidence, "sha256").hexdigest()


def canonical_advisory(advisory):
    require(re.fullmatch(ADVISORY, advisory), f"Invalid advisory ID: {advisory}")
    return ALIASES.get(advisory, advisory)


def verify_evidence(root, stem, expected, review, reviewed, now):
    folder = root / "evidence" / stem
    require(folder.resolve() == root.resolve() / "evidence" / stem,
            "Evidence folder must be inside the protected review tree")
    path = folder / "index.json"
    require(re.fullmatch(DIGEST, review["evidence_sha256"]) and file_digest(path) == review["evidence_sha256"],
            "Security evidence index digest mismatch")
    index = json.loads(path.read_bytes())
    require(all(index.get(key) == expected[key] for key in ("product", "version", "source_commit", "artifacts")),
            "Security evidence describes different artifact bytes or source")
    collected = datetime.fromisoformat(index["collected_at"])
    require(collected.utcoffset() is not None and now - MAX_AGE <= collected <= reviewed,
            "Security evidence must be current within seven days and precede the review")
    files = index["files"]
    require(isinstance(files, dict) and files, "Security evidence index needs actual evidence files")
    for name, digest in files.items():
        require(re.fullmatch(EVIDENCE_FILE, name) and name != "index.json" and re.fullmatch(DIGEST, digest),
                "Invalid evidence filename or SHA-256")
        require(file_digest(folder / name) == digest, f"Security evidence file digest mismatch: {name}")
    advisories = index["tracked_advisories"]
    require(isinstance(advisories, list), "List advisories from the exact-artifact scans and ledger")
    return files, {canonical_advisory(advisory) for advisory in advisories}


def verify_uncertain_attribution(root, path, expected, finding, reviewed, now, files):
    advisory = finding["id"]
    require(advisory in UNCERTAIN_ATTRIBUTION, f"{advisory} needs a resolved finding")
    decision_path = root / "decisions" / f"{path.stem}-{advisory}.json"
    require(decision_path.is_file() and not decision_path.is_symlink(),
            f"{advisory} needs a separate owner attribution decision")
    data = decision_path.read_bytes()
    require(finding.get("decision_sha256") == "sha256:" + hashlib.sha256(data).hexdigest(),
            f"{advisory} attribution decision digest mismatch")
    decision = json.loads(data)
    require(all(decision.get(key) == value for key, value in expected.items())
            and decision.get("advisory") == advisory
            and decision.get("decision") == "allow-uncertain-attribution",
            f"{advisory} needs an explicit owner attribution decision for these exact bytes")
    for field in ("attribution_rationale", "remaining_uncertainty", "mitigation"):
        require(decision[field].strip(), f"{advisory} attribution decision lacks {field}")
    require(decision["evidence_ref"] == finding["evidence"]
            and decision["evidence_file"] == finding["evidence_file"]
            and decision["evidence_sha256"] == files[finding["evidence_file"]],
            f"{advisory} attribution decision lacks matching immutable evidence")
    decided = datetime.fromisoformat(decision["decided_at"])
    require(decided.utcoffset() is not None and now - MAX_AGE <= decided <= reviewed,
            f"{advisory} attribution decision must be current and precede the review")


def verify_os_conditional_decision(root, path, expected, finding, reviewed, now, files):
    """Permit only the owner's exact revision 22 GRUB installer-media decision."""
    advisory = finding["id"]
    require(advisory == OS_CONDITIONAL_DECISION
            and expected["product"] == "os"
            and expected["source_commit"] == OS_CONDITIONAL_SOURCE
            and expected["artifacts"]["installer"] == OS_CONDITIONAL_INSTALLER,
            "Conditional risk decision is limited to the frozen revision 22 OS installer")
    decision_path = root / "decisions" / f"{path.stem}-{advisory}.json"
    require(decision_path.is_file() and not decision_path.is_symlink(),
            f"{advisory} needs a separate exact-artifact owner decision")
    data = decision_path.read_bytes()
    require(finding.get("decision_sha256") == "sha256:" + hashlib.sha256(data).hexdigest(),
            f"{advisory} conditional decision digest mismatch")
    decision = json.loads(data)
    require(all(decision.get(key) == value for key, value in expected.items())
            and decision.get("advisory") == advisory
            and decision.get("decision") == "accept-conditional-installer-media-risk"
            and decision.get("affected_unpatched") is True,
            f"{advisory} needs the owner's explicit affected, unpatched, exact-artifact decision")
    for field in ("exposure_conditions", "controlled_media", "remaining_risk", "secure_boot_limit", "monitoring"):
        require(isinstance(decision.get(field), str) and decision[field].strip(),
                f"{advisory} conditional decision lacks {field}")
    require(decision["evidence_ref"] == finding["evidence"]
            and decision["evidence_file"] == finding["evidence_file"]
            and decision["evidence_sha256"] == files[finding["evidence_file"]],
            f"{advisory} conditional decision lacks matching immutable evidence")
    decided = datetime.fromisoformat(decision["decided_at"])
    require(decided.utcoffset() is not None and now - MAX_AGE <= decided <= reviewed,
            f"{advisory} conditional decision must be current and precede the review")


def read_review(kind, env, root=Path("build/release/security-reviews"), now=None):
    require(kind in COVERAGE, "Unknown security review product")
    if kind == "docker":
        identities = {"manifest": env["MANIFEST_DIGEST"]}
        primary = "manifest"
    else:
        identities = {"installer": "sha256:" + env["ISO_SHA256"], "bundle": "sha256:" + env["BUNDLE_SHA256"]}
        primary = "bundle"
    require(all(re.fullmatch(DIGEST, value) for value in identities.values()), "Invalid security review artifact identity")
    path = root / (identities[primary].removeprefix("sha256:") + ".json")
    require(not path.is_symlink(), "Indirect security review file")
    review = json.loads(path.read_bytes())
    expected = {"product": kind, "version": env["VERSION"], "source_commit": env["SOURCE"],
                "artifacts": identities, "reviewer": env["GITHUB_REPOSITORY_OWNER"]}
    require(all(review.get(key) == value for key, value in expected.items()),
            "Security review does not match the owner, source, version and exact artifact bytes")
    reviewed = datetime.fromisoformat(review["reviewed_at"])
    now = now or datetime.now(timezone.utc)
    require(reviewed.utcoffset() is not None and timedelta(0) <= now - reviewed <= MAX_AGE,
            "Security review must be current, within seven days, and timestamped")
    files, tracked = verify_evidence(root, path.stem, expected, review, reviewed, now)
    checks = review["checks"]
    require(isinstance(checks, dict) and COVERAGE[kind] <= checks.keys(), "Missing required security coverage")
    for component, names in checks.items():
        require(isinstance(names, list) and names and all(name in files for name in names),
                f"Missing verified security coverage evidence for {component}")
    findings = review["findings"]
    require(isinstance(findings, list), "Findings must be an explicit reviewed list")
    seen = set()
    for finding in findings:
        advisory = canonical_advisory(finding["id"])
        require(advisory not in seen, f"Duplicate advisory ID or alias: {advisory}")
        seen.add(advisory)
        applicability = finding["applicability"]
        conditional = (kind == "os" and advisory == OS_CONDITIONAL_DECISION
                       and applicability == "confirmed-applicable"
                       and finding["status"] == "owner-accepted-conditional")
        require(conditional or (applicability in DISPOSITIONS and DISPOSITIONS[applicability] == finding["status"]),
                f"{advisory} has an applicable finding without clearance")
        require(finding["basis"].strip() and re.fullmatch(r"https://\S+", finding["evidence"])
                and finding["evidence_file"] in files, f"{advisory} is missing verified review evidence")
        if conditional:
            verify_os_conditional_decision(root, path, expected, finding, reviewed, now, files)
        elif applicability == "uncertain-attribution":
            verify_uncertain_attribution(root, path, expected, finding, reviewed, now, files)
        else:
            require("decision_sha256" not in finding, f"{advisory} has a conflicting attribution decision")
    missing = REQUIRED[kind] | tracked
    require(missing <= seen, f"Missing required advisory dispositions: {', '.join(sorted(missing - seen))}")
    return review


if __name__ == "__main__":
    try:
        product, = sys.argv[1:]
        read_review(product, os.environ)
    except (KeyError, TypeError, ValueError, OSError, AttributeError) as error:
        raise SystemExit(f"Security review rejected: {error}") from error
    print("Current exact-artifact security review verified.")
