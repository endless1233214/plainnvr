import argparse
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


def report_ffmpeg(version_path, output):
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

    print(f"### FFmpeg {release} advisory review\n")
    print(f"NVD returned {len(records)} version matches. Review affected components, linked helpers, and local patches against the saved build configuration.")
    print("Version matches require applicability review. Cross-check the [FFmpeg security list](https://ffmpeg.org/security.html) for advisories missing NVD applicability data.\n")
    for record in records:
        cve = record["cve"]["id"]
        if not re.fullmatch(r"CVE-\d{4}-\d{4,}", cve):
            raise SystemExit("Invalid CVE identifier in NVD response")
        metrics = record["cve"].get("metrics", {})
        severities = {
            (metric.get("cvssData") or {}).get("baseSeverity", metric.get("baseSeverity"))
            for name, group in metrics.items()
            if name.startswith("cvssMetric")
            for metric in group
        }
        scores = ", ".join(
            severity for severity in ("CRITICAL", "HIGH", "MEDIUM", "LOW") if severity in severities
        )
        print(f"- [{cve}](https://nvd.nist.gov/vuln/detail/{cve}) ({scores or 'no severity published'})")


def main():
    parser = argparse.ArgumentParser(description="Report published PlainNVR image scan coverage")
    commands = parser.add_subparsers(dest="command", required=True)
    trivy = commands.add_parser("trivy")
    trivy.add_argument("image")
    trivy.add_argument("report", type=Path)
    ffmpeg = commands.add_parser("ffmpeg")
    ffmpeg.add_argument("version_file", type=Path)
    ffmpeg.add_argument("output", type=Path)
    args = parser.parse_args()

    if args.command == "trivy":
        report_trivy(args.image, args.report)
    else:
        report_ffmpeg(args.version_file, args.output)


if __name__ == "__main__":
    main()
