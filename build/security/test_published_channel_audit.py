"""Verify that distribution routing does not duplicate advisory targets."""
import importlib
import json
import unittest
from pathlib import Path

audit = importlib.import_module("published-channel-audit")
TARGETS = json.loads(Path(__file__).with_name("published-go2rtc-legacy.json").read_text(encoding="utf-8"))
EXPECTED = {tag: image.split("@")[1] for image, row in TARGETS.items() for tag in row["aliases"]}


class PublishedChannelAuditTests(unittest.TestCase):
    def test_multiple_channels_map_to_one_advisory_target(self):
        report = audit.channel_report(TARGETS, EXPECTED.__getitem__)
        self.assertEqual(len(report["advisory_target_digests"]), 2)
        channels = report["channels"]
        self.assertEqual(channels["ghcr:0.1.6"]["resolved_digest"], channels["ghcr:latest"]["resolved_digest"])
        self.assertEqual(channels["TrueNAS Community 1.0.17"],
                         {"expected_digest": channels["ghcr:0.1.7"]["resolved_digest"], "status": "documented"})
        self.assertNotEqual(channels["TrueNAS Community 1.0.17"]["expected_digest"],
                            channels["ghcr:latest"]["resolved_digest"])

    def test_drift_does_not_change_pinned_advisory_targets(self):
        report = audit.channel_report(TARGETS, lambda tag: EXPECTED["0.1.7"] if tag == "latest" else EXPECTED[tag])
        self.assertEqual(report["channels"]["ghcr:latest"]["status"], "changed")
        self.assertEqual(len(report["advisory_target_digests"]), 2)

    def test_lookup_failure_keeps_the_tracked_digest(self):
        def resolve(tag):
            if tag == "latest":
                raise ValueError("Unavailable")
            return EXPECTED[tag]

        report = audit.channel_report(TARGETS, resolve)
        self.assertEqual(report["channels"]["ghcr:latest"],
                         {"status": "unverified", "expected_digest": EXPECTED["latest"]})
