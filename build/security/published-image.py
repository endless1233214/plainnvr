import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen


def report_trivy(image, path):
    report = json.loads(path.read_text(encoding="utf-8"))
    if image not in report["Metadata"]["RepoDigests"]:
        raise SystemExit(f"Trivy report does not identify {image}")

    results = report["Results"]
    if not any(result["Type"] == "alpine" and result.get("Packages") for result in results):
        raise SystemExit("Trivy did not inventory the Alpine runtime")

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
                raise SystemExit(f"Trivy did not inventory {module} in {binary}")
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


def report_advisories(records, review, image, release, profile_sha256):
    labels = {
        "confirmed-fixed": "Confirmed fixed",
        "component-excluded": "Component excluded from build",
        "not-applicable": "Not applicable",
        "confirmed-applicable-unresolved": "Confirmed applicable and unresolved",
        "insufficient-evidence": "Insufficient evidence to determine applicability",
    }
    review_matches = (
        review["image"] == image
        and review["ffmpeg_version"] == release
        and review["config_sha256"] == profile_sha256
    )
    decisions = review["decisions"] if review_matches else {}

    pending = []
    documented = []
    for record in records:
        advisory = record["cve"]
        cve = advisory["id"]
        if not re.fullmatch(r"CVE-\d{4}-\d{4,}", cve):
            raise SystemExit("Invalid CVE identifier in NVD response")

        decision = decisions.get(cve)
        if not decision or decision["nvd_last_modified"] != advisory["lastModified"]:
            pending.append(cve)
        elif decision["status"] != "confirmed-applicable-unresolved":
            documented.append((cve, decision))

    # An upstream feed can reclassify or drop a match independently of a
    # documented vulnerability. Keep confirmed open findings visible.
    confirmed = [
        (cve, decision)
        for cve, decision in decisions.items()
        if decision["status"] == "confirmed-applicable-unresolved"
    ]

    print(f"### FFmpeg {release} advisory review\n")
    print("Coverage gap: Trivy's package inventory does not discover source-built FFmpeg.")
    print("NVD version matching is supplemental. Review FFmpeg's [upstream security list](https://ffmpeg.org/security.html) for advisories missing NVD applicability data.")
    if not review_matches:
        print("Coverage gap: no documented applicability review matches this image, FFmpeg version, and build profile.")
    print(f"\nNVD version matches: {len(records)}. Matches with no current disposition: {len(pending)}.\n")

    if pending:
        print("#### Advisory matches awaiting review\n")
        for cve in pending:
            print(f"- [{cve}](https://nvd.nist.gov/vuln/detail/{cve})")
        print()

    print(f"#### Confirmed applicable and unresolved ({len(confirmed)})\n")
    for cve, decision in confirmed:
        print(f"- {cve} ({decision['severity']}) — {decision['basis']} [Evidence]({decision['reference']})")

    if documented:
        print(f"\n#### Documented applicability decisions ({len(documented)})\n")
        for cve, decision in documented:
            print(f"- {cve} ({decision['severity']}) — {labels[decision['status']]}. {decision['basis']} [Evidence]({decision['reference']})")

    if confirmed:
        raise SystemExit("Confirmed FFmpeg vulnerabilities require review")


def report_ffmpeg(image, version_path, config_path, review_path, output):
    first_line = version_path.read_text(encoding="utf-8").partition("\n")[0]
    version = re.match(r"^ffmpeg version (\d+\.\d+(?:\.\d+)?)(?= Copyright)", first_line)
    if not version:
        raise SystemExit("Could not establish the bundled FFmpeg release version")

    release = version.group(1)
    cpe = f"cpe:2.3:a:ffmpeg:ffmpeg:{release}:*:*:*:*:*:*:*"
    endpoint = "https://services.nvd.nist.gov/rest/json/cves/2.0"
    records = []
    while True:
        query = urlencode({"cpeName": cpe, "isVulnerable": "", "noRejected": "", "startIndex": len(records)})
        with urlopen(f"{endpoint}?{query}", timeout=45) as response:
            data = json.load(response)
        page = data["vulnerabilities"]
        records.extend(page)
        if len(records) >= data["totalResults"]:
            break
        if not page:
            raise SystemExit("NVD returned an incomplete FFmpeg result set")

    output.write_text(json.dumps({"cpe": cpe, "vulnerabilities": records}, indent=2) + "\n", encoding="utf-8")
    profile_sha256 = hashlib.sha256(config_path.read_bytes()).hexdigest()
    review = json.loads(review_path.read_text(encoding="utf-8"))
    report_advisories(records, review, image, release, profile_sha256)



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
    args = parser.parse_args()

    if args.command == "trivy":
        report_trivy(args.image, args.report)
    else:
        report_ffmpeg(args.image, args.version_file, args.config, args.review, args.output)


if __name__ == "__main__":
    main()
