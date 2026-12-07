"""Audit the shipped go2rtc application's source identity and advisories."""
import argparse
import hashlib
import importlib
import json
import re
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

monitor = importlib.import_module("published-image")
ADVISORY = "https://github.com/blakeblackshear/frigate/security/advisories/GHSA-4xp7-86rr-9758"
UPSTREAM = "https://api.github.com/repos/AlexxIT/go2rtc/security-advisories?per_page=100"
SOURCE = "e3d59e553dfd0085889a2956281cfc0fd78bb7b4d6269d1c90c217d2ffcf2c7b"
PATCH = "98517f02624b0057bffc324770bd31be3e1f7c61a6fc506446861c7d207ee40e"


def legacy_images():
    return json.loads(Path(__file__).with_name('published-go2rtc-legacy.json').read_text(encoding='utf-8'))


def inventory(image, version_output, checksum, build_record):
    if not re.search(r"\b1\.9\.14\b", version_output):
        raise ValueError("Expected the audited upstream go2rtc 1.9.14 release")
    expected = {"upstream_version": "1.9.14", "source_sha256": SOURCE, "binary_sha256": checksum}
    if not build_record:
        entry = legacy_images().get(image, {})
        if entry.get('binary_sha256') != checksum:
            raise ValueError("A missing go2rtc build record is allowed only for the inventoried legacy image")
        return {**expected, "patch_sha256": None, "aliases": entry["aliases"],
                "evidence": "archived Docker build and binary inventory"}
    fields = [line.split("=", 1) for line in build_record.splitlines()]
    recorded = dict(fields)
    expected["patch_sha256"] = PATCH
    if len(fields) != len(expected) or recorded != expected:
        raise ValueError("go2rtc source, patch or executable does not match the audited build record")
    return {**expected, "evidence": "embedded build record and matching executable checksum"}


def upstream_advisories():
    url = UPSTREAM
    advisories = []
    while url:
        with urlopen(Request(url, headers={"Accept": "application/vnd.github+json",
                                          "User-Agent": "PlainNVR-security-monitor"}), timeout=45) as response:
            page = json.load(response)
            if not isinstance(page, list):
                raise ValueError("Unexpected upstream go2rtc advisory feed")
            advisories.extend(page)
            next_link = re.search(r'<([^>]+)>;\s*rel="next"', response.headers.get("Link", ""))
            url = next_link.group(1) if next_link else None
            if url and not url.startswith("https://api.github.com/repos/AlexxIT/go2rtc/security-advisories?"):
                raise ValueError("Unexpected upstream advisory pagination URL")
    return [item for item in advisories if not item.get("withdrawn_at")]


def report(info, output, get_nvd=monitor.fetch_advisories, get_upstream=upstream_advisories):
    patched = info["patch_sha256"] == PATCH
    status = "verified-remediation" if patched else "confirmed-applicable-unresolved"
    print("### go2rtc application source\n")
    for key, value in info.items():
        print(f"- {key}: {value}")
    print(f"- [GHSA-4xp7-86rr-9758]({ADVISORY}): {status}. Review covers the audited 1.9.14 request and response readers.")
    (output / "go2rtc-application-inventory.json").write_text(
        json.dumps({**info, "advisory": ADVISORY, "advisory_id": "GHSA-4xp7-86rr-9758", "disposition": status}, indent=2) + "\n"
    )
    try:
        nvd = get_nvd(info["upstream_version"], vendor="alexxit", product="go2rtc")
        upstream = get_upstream()
        candidates = {item["cve"]["id"] for item in nvd["vulnerabilities"]}
        candidates.update(item["ghsa_id"] for item in upstream)
        (output / "go2rtc-advisories.json").write_text(json.dumps({"nvd": nvd, "upstream": upstream}, indent=2) + "\n")
        if candidates:
            print(f"New applicability review required: {', '.join(sorted(candidates))}.")
    except (URLError, TimeoutError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"**go2rtc advisory feed unavailable or incomplete.** {exc}")
        return monitor.FEED_UNAVAILABLE if patched else monitor.CONFIRMED_VULNERABILITY
    if not patched:
        return monitor.CONFIRMED_VULNERABILITY
    return monitor.REVIEW_REQUIRED if candidates else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image")
    parser.add_argument("version_file", type=Path)
    parser.add_argument("executable", type=Path)
    parser.add_argument("build_record", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        with args.executable.open("rb") as stream:
            checksum = hashlib.file_digest(stream, "sha256").hexdigest()
        record = args.build_record.read_text(encoding="utf-8")
        info = inventory(args.image, args.version_file.read_text(encoding="utf-8"), checksum, record)
        return report({"image": args.image, **info}, args.output)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"**Incomplete go2rtc inventory.** {exc}")
        return monitor.INVENTORY_INCOMPLETE


if __name__ == "__main__":
    raise SystemExit(main())
