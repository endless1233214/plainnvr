import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen


INVENTORY_INCOMPLETE = 2
FEED_UNAVAILABLE = 3
REVIEW_REQUIRED = 4
CONFIRMED_VULNERABILITY = 5
KNOWN_SEVERITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
REVIEW_SEVERITIES = {"HIGH", "CRITICAL", "UNKNOWN"}
DECISIONS = {
    "confirmed-fixed": "Confirmed fixed",
    "component-excluded": "Component excluded from build",
    "not-applicable": "Not applicable",
    "confirmed-applicable-unresolved": "Confirmed applicable and unresolved",
    "insufficient-evidence": "Insufficient evidence to determine applicability",
}
OPEN = "confirmed-applicable-unresolved"


def release_manifest(path):
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if (
        manifest["platform"] != "linux/amd64"
        or not re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"])
        or not re.fullmatch(r"ghcr\.io/endless1233214/plainnvr@sha256:[0-9a-f]{64}", manifest["image"])
        or not re.fullmatch(r"[0-9a-f]{40}", manifest["source_commit"])
        or not re.fullmatch(r"ffmpeg-\d+\.\d+\.\d+-decisions\.json", manifest["ffmpeg_review"])
    ):
        raise ValueError("Invalid monitored release identity")
    review = path.with_name(manifest["ffmpeg_review"])
    if not review.is_file():
        raise ValueError("Missing FFmpeg review referenced by the release manifest")
    return manifest, review


def severity(advisory):
    levels = set()
    for version, metrics in advisory.get("metrics", {}).items():
        if not version.startswith("cvssMetric"):
            continue
        for metric in metrics:
            level = metric.get("cvssData", {}).get("baseSeverity") or metric.get("baseSeverity")
            if level in KNOWN_SEVERITIES:
                levels.add(level)
    return next((level for level in ("CRITICAL", "HIGH", "MEDIUM", "LOW") if level in levels), "UNKNOWN")


def report_trivy(image, path):
    report = json.loads(path.read_text(encoding="utf-8"))
    if image not in report["Metadata"]["RepoDigests"]:
        raise ValueError(f"Trivy report does not identify {image}")

    results = report["Results"]
    if not any(result["Type"] == "alpine" and result.get("Packages") for result in results):
        raise ValueError("Trivy did not inventory the Alpine runtime")

    print("### Published Linux/amd64 image\n")
    print(f"Scanned {image}.\n")
    required = {
        "usr/local/bin/go2rtc": ("stdlib", "github.com/pion/dtls/v3", "golang.org/x/net"),
        "usr/local/bin/plainnvr-tapoctl": ("stdlib",),
    }
    binaries = {
        result["Target"]: {pkg["Name"]: pkg.get("Version") for pkg in (result.get("Packages") or [])}
        for result in results
        if result["Type"] == "gobinary"
    }
    for binary, modules in required.items():
        for module in modules:
            version = binaries.get(binary, {}).get(module)
            if not version:
                raise ValueError(f"Trivy did not inventory {module} in {binary}")
            print(f"- {binary} includes {module} {version}")

    findings = [
        f"{item['VulnerabilityID']} in {item['PkgName']} ({item['Severity']})"
        for result in results
        for item in result.get("Vulnerabilities") or []
    ]
    print("\nTrivy HIGH or CRITICAL findings:", len(findings))
    for finding in findings:
        print(f"- {finding}")
    print()
    return CONFIRMED_VULNERABILITY if findings else 0


def report_advisories(records, review, image, release, profile_sha256, feed_error=None):
    same_digest = review["image"] == image
    current_profile = (
        same_digest and review["ffmpeg_version"] == release and review["config_sha256"] == profile_sha256
    )
    decisions = review["decisions"] if same_digest else {}
    pending = {}
    stale = {}
    documented = {}
    matched = set()
    print(f"### FFmpeg {release} advisory review\n")
    print("Automated coverage is limited to NVD version matches. Manually review [FFmpeg upstream security advisories](https://ffmpeg.org/security.html) for gaps.")
    if feed_error:
        print(f"\n**Feed failure.** NVD data unavailable or incomplete. {feed_error}")
    else:
        print(f"\nNVD version matches: {len(records)}.")
    if not current_profile:
        print("\n**Stale review profile.** The review does not match the digest, version and configuration hash.")
    for record in records:
        advisory = record["cve"]
        cve = advisory["id"]
        matched.add(cve)
        level = severity(advisory)
        decision = decisions.get(cve)
        if decision is None:
            pending[cve] = (level, "New match")
        elif not current_profile or decision["nvd_last_modified"] != advisory["lastModified"]:
            stale[cve] = (level, "Review profile or advisory revision changed")
            pending[cve] = (level, "Reassess applicability against current evidence")
        elif decision["status"] not in (OPEN, "insufficient-evidence"):
            documented[cve] = decision

    confirmed = {}
    for cve, decision in decisions.items():
        if decision["status"] == OPEN:
            confirmed[cve] = decision
        elif decision["status"] == "insufficient-evidence":
            level = pending.get(cve, (decision["severity"],))[0]
            pending[cve] = (level, f"Insufficient evidence. {decision['basis']}")

    for heading, matches in (("Stale dispositions", stale), ("Pending applicability reviews", pending)):
        print(f"\n#### {heading} ({len(matches)})\n")
        for cve, (level, reason) in matches.items():
            print(f"- [{cve}](https://nvd.nist.gov/vuln/detail/{cve}) ({level}) — {reason}")
    print(f"\n#### Confirmed applicable and unresolved ({len(confirmed)})\n")
    for cve, decision in confirmed.items():
        retained = " (retained from recorded evidence)" if cve not in matched else ""
        print(f"- {cve} ({decision['severity']}){retained} — {decision['basis']} [Evidence]({decision['reference']})")
    print(f"\n#### Current dispositions ({len(documented)})\n")
    for cve, decision in documented.items():
        print(f"- {cve} ({decision['severity']}) — {DECISIONS[decision['status']]}. {decision['basis']} [Evidence]({decision['reference']})")

    if confirmed:
        return CONFIRMED_VULNERABILITY
    if feed_error:
        return FEED_UNAVAILABLE
    if not current_profile or any(
        level in REVIEW_SEVERITIES or decisions.get(cve, {}).get("status") == "insufficient-evidence"
        for cve, (level, _) in pending.items()
    ):
        return REVIEW_REQUIRED
    return 0


def fetch_nvd(**filters):
    endpoint = "https://services.nvd.nist.gov/rest/json/cves/2.0"
    records = []
    seen = set()
    total = None
    while True:
        query = urlencode({**filters, "noRejected": "", "startIndex": len(records)})
        with urlopen(f"{endpoint}?{query}", timeout=45) as response:
            data = json.load(response)
        page = data["vulnerabilities"]
        if total is None:
            total = data["totalResults"]
        if total != data["totalResults"] or data["startIndex"] != len(records):
            raise ValueError("NVD result set changed during pagination")
        for record in page:
            advisory = record["cve"]
            cve = advisory["id"]
            if not re.fullmatch(r"CVE-\d{4}-\d{4,}", cve) or cve in seen or not advisory["lastModified"]:
                raise ValueError("Invalid or duplicate advisory in NVD results")
            severity(advisory)
            seen.add(cve)
        records.extend(page)
        if len(records) == total:
            return records
        if not page or len(records) > total:
            raise ValueError("NVD returned an incomplete result set")


def fetch_advisories(release, *, vendor="ffmpeg", product="ffmpeg"):
    cpe = f"cpe:2.3:a:{vendor}:{product}:{release}:*:*:*:*:*:*:*"
    return {"cpe": cpe, "vulnerabilities": fetch_nvd(cpeName=cpe, isVulnerable="")}


def report_ffmpeg(image, version_path, config_path, review_path, output):
    first_line = version_path.read_text(encoding="utf-8").partition("\n")[0]
    version = re.match(r"^ffmpeg version (\d+\.\d+(?:\.\d+)?)(?= Copyright)", first_line)
    if not version:
        raise ValueError("Could not establish the bundled FFmpeg release version")

    release = version.group(1)
    profile_sha256 = hashlib.sha256(config_path.read_bytes()).hexdigest()
    review = json.loads(review_path.read_text(encoding="utf-8"))
    for cve, decision in review["decisions"].items():
        if (
            not re.fullmatch(r"CVE-\d{4}-\d{4,}", cve)
            or decision.get("status") not in DECISIONS
            or not all(decision.get(key) for key in ("nvd_last_modified", "severity", "basis", "reference"))
        ):
            raise ValueError(f"Invalid applicability disposition for {cve}")
    try:
        data = fetch_advisories(release)
    except (URLError, TimeoutError, ValueError, KeyError, TypeError, AttributeError) as error:
        return report_advisories([], review, image, release, profile_sha256, feed_error=str(error))
    output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return report_advisories(data["vulnerabilities"], review, image, release, profile_sha256)



def main():
    parser = argparse.ArgumentParser(description="Report published PlainNVR image scan coverage")
    commands = parser.add_subparsers(dest="command", required=True)
    trivy = commands.add_parser("trivy")
    trivy.add_argument("image")
    trivy.add_argument("report", type=Path)
    ffmpeg = commands.add_parser("ffmpeg")
    ffmpeg.add_argument("image")
    ffmpeg.add_argument("version_file", type=Path)
    ffmpeg.add_argument("config", type=Path)
    ffmpeg.add_argument("review", type=Path)
    ffmpeg.add_argument("output", type=Path)
    manifest = commands.add_parser("manifest")
    manifest.add_argument("path", type=Path)
    args = parser.parse_args()

    try:
        if args.command == "manifest":
            release, review = release_manifest(args.path)
            print(f"image={release['image']}\nplatform={release['platform']}\nreview={review}")
            return 0
        if args.command == "trivy":
            return report_trivy(args.image, args.report)
        return report_ffmpeg(args.image, args.version_file, args.config, args.review, args.output)
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(f"**Incomplete inventory or invalid review input.** {error}")
        return INVENTORY_INCOMPLETE


if __name__ == "__main__":
    raise SystemExit(main())
