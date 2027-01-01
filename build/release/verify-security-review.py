"""Require a current protected-branch security decision for exact release bytes."""
import base64
import hashlib
import json
import os
import re
import sys
from urllib import request as urllib_request
from datetime import datetime, timedelta, timezone
from pathlib import Path

DIGEST = r"sha256:[a-f0-9]{64}"
ADVISORY = r"(?:CVE-[0-9]{4}-[0-9]{4,}|GHSA(?:-[a-z0-9]{4}){3}|GO-[0-9]{4}-[0-9]+|CODEQL-[0-9]+)"
EVIDENCE_FILE = r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}"
MAX_AGE = timedelta(days=7)
COVERAGE = {
    "docker": {"alpine", "cpython", "expat", "ffmpeg", "go", "go2rtc", "openssl"},
    "os": {"debian-runtime", "installer", "xorg-runtime", "xorg-installer", "kernel", "openssh", "xwayland",
           "expat", "ffmpeg", "go", "go2rtc", "github-alerts"},
}
SHARED_FINDINGS = {
    "CVE-2025-25468", "CVE-2025-25469", "CVE-2026-144456", "CVE-2026-145314", "CVE-2026-113351", "CVE-2026-115506", "CVE-2026-117610", "CVE-2026-118370",
    "CVE-2026-137951", "CVE-2026-137992", "CVE-2026-139881", "CVE-2026-141595", "CVE-2026-141596",
    "GHSA-4xp7-86rr-9758", "GO-2026-6278", "GO-2026-5932",
    "CVE-2026-97044", "CVE-2026-97047", "CVE-2026-97048", "CVE-2026-97049", "CVE-2026-97050", "CVE-2026-97053",
}
REQUIRED = {
    "docker": SHARED_FINDINGS | {"CVE-2026-103995", "CVE-2026-114583", "CVE-2026-115557", "CVE-2026-116566", "CVE-2026-119586"},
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
OS_GRUB_CURRENT = {
    "CVE-2026-138643", "CVE-2026-138623", "CVE-2026-138620", "CVE-2026-136678",
    "CVE-2026-128422", "CVE-2026-128421", "CVE-2026-128419", "CVE-2026-128418",
    "CVE-2026-115872", "CVE-2026-113747", "CVE-2026-112817", "CVE-2026-112713",
    "CVE-2026-103945", "CVE-2026-92728", "CVE-2026-13017",
    "CVE-2025-4382", "CVE-2024-56738",
}
OS_CONDITIONAL_ADVISORIES = OS_GRUB_CURRENT | {OS_CONDITIONAL_DECISION}
OS_FFMPEG_CURRENT = {f"CVE-2026-151{number:03d}" for number in range(18, 46)} | {"CVE-2026-150003", "CVE-2026-150646"}
REQUIRED["os"] |= OS_GRUB_CURRENT | OS_FFMPEG_CURRENT | {f"CODEQL-{number}" for number in range(10, 24)}
REQUIRED["docker"] |= OS_FFMPEG_CURRENT | {f"CODEQL-{number}" for number in range(10, 24)}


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


def github_json(path):
    token = os.environ.get("GH_TOKEN", "")
    require(bool(token), "Independent GRUB review verification needs GH_TOKEN")
    request = urllib_request.Request(
        "https://api.github.com/" + path,
        headers={"Authorization": "Bearer " + token,
                 "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28"},
    )
    with urllib_request.urlopen(request, timeout=10) as response:
        return json.load(response)


def verify_live_independent_review(expected, independent, advisory):
    number = independent["pull_request"].rsplit("/", 1)[1]
    repo = f"repos/{expected['reviewer']}/plainnvr/pulls/{number}"
    pull = github_json(repo)
    require(pull.get("merged_at") and pull.get("base", {}).get("ref") == "main",
            "Independent GRUB review PR must be merged into protected main")
    head = pull.get("head", {}).get("sha")
    require(re.fullmatch(r"[a-f0-9]{40}", head or ""), "Invalid independent review PR head")
    files = github_json(repo + "/files?per_page=100")
    draft_path = independent["draft_path"]
    require(any(item.get("filename") == draft_path for item in files),
            "Independent review PR did not include the exact risk draft")
    content = github_json(f"repos/{expected['reviewer']}/plainnvr/contents/{draft_path}?ref={head}")
    draft = base64.b64decode(content["content"])
    require("sha256:" + hashlib.sha256(draft).hexdigest() == independent["draft_sha256"],
            "Independently reviewed risk draft digest mismatch")
    draft_text = draft.decode("utf-8")
    require(all(value in draft_text for value in (
                advisory, expected["source_commit"],
                expected["artifacts"]["installer"], expected["artifacts"]["bundle"])),
            "Independently reviewed risk draft lacks exact artifact identities")
    reviews = github_json(repo + "/reviews?per_page=100")
    require(any(review.get("state") == "APPROVED"
                and review.get("user", {}).get("login", "").casefold() == independent["reviewer"].casefold()
                and review.get("commit_id") == head
                and datetime.fromisoformat(review["submitted_at"].replace("Z", "+00:00"))
                    == datetime.fromisoformat(independent["reviewed_at"])
                for review in reviews),
            "No current independent approval of the exact decision PR head")


def verify_os_conditional_decision(root, path, expected, finding, reviewed, now, files):
    """Require a separate, independently reviewed owner decision for exact OS bytes."""
    advisory = finding["id"]
    require(advisory in OS_CONDITIONAL_ADVISORIES and expected["product"] == "os",
            "Conditional risk decision is limited to individually reviewed OS GRUB advisories")
    decision_path = root / "decisions" / f"{path.stem}-{advisory}.json"
    require(decision_path.is_file() and not decision_path.is_symlink(),
            f"{advisory} needs a separate exact-artifact owner decision")
    data = decision_path.read_bytes()
    require(finding.get("decision_sha256") == "sha256:" + hashlib.sha256(data).hexdigest(),
            f"{advisory} conditional decision digest mismatch")
    decision = json.loads(data)
    require(all(decision.get(key) == value for key, value in expected.items())
            and decision.get("advisory") == advisory
            and decision.get("decision") == "accept-conditional-grub-risk"
            and decision.get("affected_unpatched") is True,
            f"{advisory} needs the owner's explicit affected, unpatched, exact-artifact decision")
    for field in ("exposure_conditions", "controlled_media", "remaining_risk", "secure_boot_limit",
                  "installed_boot_exposure", "monitoring"):
        require(isinstance(decision.get(field), str) and decision[field].strip(),
                f"{advisory} conditional decision lacks {field}")
    independent = decision.get("independent_review")
    require(isinstance(independent, dict)
            and isinstance(independent.get("reviewer"), str)
            and independent["reviewer"].strip()
            and independent["reviewer"].casefold() != expected["reviewer"].casefold()
            and re.fullmatch(r"https://github\.com/" + re.escape(expected["reviewer"])
                             + r"/plainnvr/pull/[1-9][0-9]*", independent.get("pull_request", ""))
            and re.fullmatch(r"docs/qualification/[A-Za-z0-9_./-]+/GRUB-OWNER-DECISION-DRAFT\.md",
                             independent.get("draft_path", ""))
            and ".." not in independent["draft_path"].split("/")
            and re.fullmatch(DIGEST, independent.get("draft_sha256", ""))
            and independent.get("conclusion") == "approved-exact-artifact-risk",
            f"{advisory} needs an independent exact-artifact review")
    independently_reviewed = datetime.fromisoformat(independent["reviewed_at"])
    require(independently_reviewed.utcoffset() is not None
            and now - MAX_AGE <= independently_reviewed <= reviewed,
            f"{advisory} independent review must be current and precede the security review")
    require(decision["evidence_ref"] == finding["evidence"]
            and decision["evidence_file"] == finding["evidence_file"]
            and decision["evidence_sha256"] == files[finding["evidence_file"]],
            f"{advisory} conditional decision lacks matching immutable evidence")
    decided = datetime.fromisoformat(decision["decided_at"])
    require(decided.utcoffset() is not None and independently_reviewed <= decided
            and now - MAX_AGE <= decided <= reviewed,
            f"{advisory} conditional decision must be current and precede the review")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        verify_live_independent_review(expected, independent, advisory)



TAPO_SOURCE = "c21d37fac81a0838b2fc09bd5478062fd88cbc6d"
TAPO_MANIFEST = "sha256:54600b35ed5e122a17f9155615df7205e38fae583cae946bcf435a0932d4ef64"
TAPO_ARTIFACT = 18412949691
TAPO_CONDITIONS = {
    "independent_device_fingerprint_at_enrollment",
    "independent_device_fingerprint_at_replacement",
    "trusted_management_accounts",
    "protected_management_access",
    "restricted_database_and_backup_writes",
    "disable_controls_without_verified_identity",
}


def verify_tapo_conditional_decision(root, path, expected, finding, reviewed, now, files):
    """One owner-approved conditional mitigation for the selected AMD64 artifact."""
    require(expected["product"] == "docker" and expected["version"] == "0.1.12"
            and expected["source_commit"] == TAPO_SOURCE
            and expected["artifacts"] == {"manifest": TAPO_MANIFEST}
            and expected["reviewer"] == "endless1233214"
            and finding["id"] == "CODEQL-23",
            "Tapo conditional decision is limited to the selected source and manifest")
    relative = f"build/release/security-reviews/decisions/{path.stem}-CODEQL-23.json"
    decision_path = root / "decisions" / f"{path.stem}-CODEQL-23.json"
    data_digest = file_digest(decision_path)
    require(finding.get("decision_sha256") == data_digest, "Tapo decision digest mismatch")
    decision = json.loads(decision_path.read_bytes())
    require(all(decision.get(key) == value for key, value in expected.items())
            and decision.get("artifact_id") == TAPO_ARTIFACT
            and decision.get("advisory") == "CODEQL-23"
            and decision.get("decision") == "accept-conditional-tapo-mitigation",
            "Tapo decision does not match the exact artifact and owner")
    conditions = decision.get("supported_use_conditions", {})
    require(isinstance(conditions, dict) and set(conditions) == TAPO_CONDITIONS
            and all(value is True for value in conditions.values()),
            "Tapo decision lacks approved supported-use conditions")
    require(isinstance(decision.get("remaining_risk"), str) and decision["remaining_risk"].strip(),
            "Tapo decision lacks residual risk")
    require(decision.get("evidence_ref") == finding["evidence"]
            and decision.get("evidence_file") == finding["evidence_file"]
            and decision.get("evidence_sha256") == files[finding["evidence_file"]],
            "Tapo decision lacks matching immutable evidence")
    guidance = decision.get("customer_guidance_file")
    require(guidance in files and decision.get("customer_guidance_sha256") == files[guidance],
            "Tapo decision lacks verified customer guidance")
    decided = datetime.fromisoformat(decision["decided_at"])
    require(decided.utcoffset() is not None and now - MAX_AGE <= decided <= reviewed,
            "Tapo decision must be current and precede the review")
    number = decision.get("owner_approval_pr")
    require(type(number) is int and number > 0, "Tapo decision needs authenticated owner approval")
    repo = "repos/endless1233214/plainnvr"
    pull = github_json(f"{repo}/pulls/{number}")
    require(pull.get("merged_at") and pull.get("base", {}).get("ref") == "main"
            and pull.get("user", {}).get("login") == expected["reviewer"]
            and pull.get("merged_by", {}).get("login") == expected["reviewer"],
            "Tapo approval PR must be owner-authored and owner-merged into protected main")
    merged = datetime.fromisoformat(pull["merged_at"].replace("Z", "+00:00"))
    require(now - MAX_AGE <= merged <= now, "Tapo owner approval must be current")
    head = pull.get("head", {}).get("sha", "")
    require(re.fullmatch(r"[a-f0-9]{40}", head), "Invalid Tapo approval PR head")
    content = github_json(f"{repo}/contents/{relative}?ref={head}")
    approved = base64.b64decode(content["content"])
    require("sha256:" + hashlib.sha256(approved).hexdigest() == data_digest,
            "Owner-approved Tapo decision differs from protected decision")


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
        conditional = (kind == "os" and advisory in OS_CONDITIONAL_ADVISORIES
                       and applicability == "confirmed-applicable"
                       and finding["status"] == "owner-accepted-conditional")
        tapo_conditional = (kind == "docker" and advisory == "CODEQL-23"
                            and applicability == "conditional"
                            and finding["status"] == "owner-accepted-conditional")
        require(conditional or tapo_conditional or (applicability in DISPOSITIONS and DISPOSITIONS[applicability] == finding["status"]),
                f"{advisory} has an applicable finding without clearance")
        require(finding["basis"].strip() and re.fullmatch(r"https://\S+", finding["evidence"])
                and finding["evidence_file"] in files, f"{advisory} is missing verified review evidence")
        if conditional:
            verify_os_conditional_decision(root, path, expected, finding, reviewed, now, files)
        elif tapo_conditional:
            require(env.get("ARTIFACT_ID") == str(TAPO_ARTIFACT),
                    "Tapo conditional release requires the selected hosted artifact ID")
            verify_tapo_conditional_decision(root, path, expected, finding, reviewed, now, files)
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
