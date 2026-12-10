"""Check exact CPython, its bundled Expat and their Alpine package coverage."""
import argparse
from html.parser import HTMLParser
from importlib import import_module
import json
from pathlib import Path
import re
from urllib.error import URLError
from urllib.request import urlopen


image_monitor = import_module("published-image")
PSF = "https://mail.python.org/archives/list/security-announce%40python.org/"
CVE_LIST = "https://raw.githubusercontent.com/CVEProject/cvelistV5/main/cves"
CVE = re.compile(r"CVE-(\d{4})-(\d{4,})")
VERSION = re.compile(r"(\d+(?:\.\d+){0,2})(?:(a|b|rc)(\d+))?")
SYSTEM_PACKAGES = {"libssl3", "libcrypto3", "sqlite-libs", "libbz2", "xz-libs", "zlib"}


class AnnouncementTitles(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.titles = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.in_title = "thread-title" in dict(attrs).get("class", "").split()

    def handle_endtag(self, tag):
        if tag == "a":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title and data.strip():
            self.titles.append(data.strip())


def fetch(url):
    with urlopen(url, timeout=35) as response:
        return response.read()


def psf_ids():
    titles = AnnouncementTitles()
    titles.feed(fetch(PSF + "latest").decode())
    if not titles.titles:
        raise ValueError("Missing Python Security Announce index")
    return {match.group() for title in titles.titles if (match := CVE.search(title))}


def ranges(version, entries):
    def value(text):
        numbers, stage, serial = VERSION.fullmatch(text).groups()
        parts = tuple(map(int, numbers.split(".")))
        return (*parts, *(0 for _ in range(3 - len(parts))), ("a", "b", "rc", None).index(stage), int(serial or 0))

    installed = value(version)
    supported = False
    for entry in entries:
        if entry.get("changes"):
            return None
        pattern = entry.get("version", "")
        maximum = entry.get("lessThan") or entry.get("lessThanOrEqual")
        if entry.get("versionType") == "git":
            continue
        if not VERSION.fullmatch(pattern) or (maximum and not VERSION.fullmatch(maximum)):
            return None
        supported = True
        if maximum:
            before = installed <= value(maximum) if "lessThanOrEqual" in entry else installed < value(maximum)
            if value(pattern) <= installed and before:
                return entry["status"]
        elif installed == value(pattern):
            return entry["status"]
    return "out-of-range" if supported else None


def check_coverage(inventory, trivy):
    if inventory["implementation"] != "cpython":
        raise ValueError("Expected source-built CPython")
    for component in ("cpython", "expat"):
        if not re.fullmatch(r"\d+\.\d+\.\d+", inventory[component]):
            raise ValueError(f"Missing version for {component}")
    for name in ("binary_sha256", "expat_module_sha256"):
        if not re.fullmatch(r"[0-9a-f]{64}", inventory[name]):
            raise ValueError(f"Missing hash for {name}")
    if inventory["pip_installed"] is not False:
        raise ValueError("Unexpected installed pip requires its own advisory coverage")
    if set(inventory["system_apk"]) != SYSTEM_PACKAGES:
        raise ValueError("Missing Python system-library inventory")
    packages = {item["Name"]: item["Version"] for result in trivy["Results"] if result["Type"] == "alpine"
                for item in result.get("Packages", [])}
    if any(packages.get(name) != version for name, version in inventory["system_apk"].items()):
        raise ValueError("Trivy coverage does not match Python's linked Alpine libraries")


def discover(component, vendor, product, version):
    exact = image_monitor.fetch_advisories(version, vendor=vendor, product=product)
    identifiers = {row["cve"]["id"] for row in exact["vulnerabilities"]}
    if component == "cpython":
        identifiers |= psf_ids()
    else:
        # NVD CPE assignments can lag publication. Compare recent Expat CNA ranges independently.
        listings = image_monitor.fetch_nvd(keywordSearch="libexpat")
        identifiers |= {record["cve"]["id"] for record in listings if record["cve"]["published"] >= "2026-10-01"}
    return identifiers


def check_component(component, version, ids, review, output):
    pending = []
    confirmed = []
    records = {}
    entries = review.get(component, {})
    dispositions = entries.get("decisions", {}) if entries.get("version") == version else {}
    for advisory in sorted(ids | set(dispositions)):
        year, number = CVE.fullmatch(advisory).groups()
        document = json.loads(fetch(f"{CVE_LIST}/{year}/{number[:-3]}xxx/{advisory}.json"))
        metadata = document["cveMetadata"]
        if metadata["cveId"] != advisory:
            raise ValueError("CVE Program record identity mismatch")
        if metadata["state"] == "REJECTED":
            continue
        affected = [entry for entry in document["containers"]["cna"]["affected"]
                    if entry["product"].lower() in {"cpython", "python"} and component == "cpython"
                    or entry["product"].lower() in {"libexpat", "expat"} and component == "expat"]
        if not affected:
            # A Python Security Announce notice can cover pip or another product.
            if component == "cpython" and any(
                item["product"].lower() == "pip" for item in document["containers"]["cna"]["affected"]
            ):
                continue
            pending.append(advisory)
        records[advisory] = document
        decision = dispositions.get(advisory)
        if decision and decision["updated"] == metadata["dateUpdated"]:
            status = decision["status"]
            if status == "confirmed-applicable":
                confirmed.append(advisory)
            elif status != "reviewed":
                pending.append(advisory)
            print(f"- {advisory} ({status}) — {decision['basis']}")
        elif decision and decision["status"] == "confirmed-applicable":
            confirmed.append(advisory)
            pending.append(advisory)
        elif affected:
            for entry in affected:
                status = ranges(version, entry["versions"])
                if status == "out-of-range":
                    status = entry.get("defaultStatus")
                if status != "unaffected":
                    pending.append(advisory)
                    break
    (output / f"{component}-cve-program.json").write_text(json.dumps(records, indent=2) + "\n")
    print(f"**{component} {version}** — {len(records)} records checked. "
          f"Confirmed: {', '.join(confirmed) or 'none'}. Review: {', '.join(sorted(set(pending))) or 'none'}.")
    return image_monitor.CONFIRMED_VULNERABILITY if confirmed else image_monitor.REVIEW_REQUIRED if pending else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("trivy", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        inventory = json.loads(args.inventory.read_text())
        check_coverage(inventory, json.loads(args.trivy.read_text()))
        review = json.loads(args.review.read_text())
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        print(f"**Incomplete Python inventory.** {exc}")
        return image_monitor.INVENTORY_INCOMPLETE
    print("### Source-built CPython and Expat")
    print(f"Linked APK libraries verified against Trivy: {', '.join(sorted(inventory['system_apk']))}.")
    results = []
    for component, vendor, product in (("cpython", "python", "python"), ("expat", "libexpat", "expat")):
        try:
            version = inventory[component]
            results.append(check_component(component, version, discover(component, vendor, product, version), review, args.output))
        except (URLError, TimeoutError, ValueError, KeyError, TypeError, AttributeError) as exc:
            print(f"**{component} advisory feed unavailable or incomplete.** {exc}")
            entries = review.get(component, {})
            retained = sorted(cve for cve, item in entries.get("decisions", {}).items()
                              if entries.get("version") == inventory[component]
                              and item.get("status") == "confirmed-applicable")
            if retained:
                print(f"Recorded unresolved findings still apply to this version: {', '.join(retained)}.")
            results.append(image_monitor.CONFIRMED_VULNERABILITY if retained else image_monitor.FEED_UNAVAILABLE)
    if image_monitor.CONFIRMED_VULNERABILITY in results:
        return image_monitor.CONFIRMED_VULNERABILITY
    if image_monitor.FEED_UNAVAILABLE in results:
        return image_monitor.FEED_UNAVAILABLE
    return max(results)


if __name__ == "__main__":
    raise SystemExit(main())
