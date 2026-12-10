"""Record distribution channels independently of immutable advisory targets."""
import json
import re
import subprocess
import sys
from pathlib import Path

IMAGE = "ghcr.io/endless1233214/plainnvr"
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")


def resolve_tag(tag):
    result = subprocess.run(
        ["docker", "buildx", "imagetools", "inspect", f"{IMAGE}:{tag}", "--format", "{{.Manifest.Digest}}"],
        capture_output=True, text=True, timeout=60,
    )
    digest = result.stdout.strip()
    if result.returncode or not DIGEST.fullmatch(digest):
        raise ValueError("Registry digest could not be verified")
    return digest


def channel_report(targets, resolve=resolve_tag):
    channels = {}
    for image, row in targets.items():
        repository, expected = image.split("@")
        if repository != IMAGE or not DIGEST.fullmatch(expected):
            raise ValueError("Invalid advisory target digest")
        for tag in row["aliases"]:
            channel = f"ghcr:{tag}"
            if channel in channels or not re.fullmatch(r"(?:latest|[0-9]+\.[0-9]+\.[0-9]+)", tag):
                raise ValueError("Invalid or duplicate registry channel")
            try:
                actual = resolve(tag)
            except (ValueError, OSError, subprocess.TimeoutExpired):
                channels[channel] = {"expected_digest": expected, "status": "unverified"}
                continue
            channels[channel] = {
                "expected_digest": expected, "resolved_digest": actual,
                "status": "verified" if actual == expected else "changed",
            }
        for name in row.get("documented_channels", []):
            if name in channels:
                raise ValueError("Duplicate documented channel")
            channels[name] = {"expected_digest": expected, "status": "documented"}
    return {"advisory_target_digests": sorted(image.split("@", 1)[1] for image in targets),
            "channels": channels}


if __name__ == "__main__":
    output = Path(sys.argv[1])
    targets = Path(__file__).with_name("published-go2rtc-legacy.json")
    report = channel_report(json.loads(targets.read_text(encoding="utf-8")))
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("### Published distribution channels\n")
    for name, row in report["channels"].items():
        summary = f"- {name} · {row['status']} · expected `{row['expected_digest']}`"
        if "resolved_digest" in row and row["resolved_digest"] != row["expected_digest"]:
            summary += f" · registry returned `{row['resolved_digest']}`"
        print(summary)
    sys.exit(any(row["status"] not in {"verified", "documented"} for row in report["channels"].values()))
