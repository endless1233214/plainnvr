import importlib
import unittest

scanner = importlib.import_module("python-runtime-scan")


class PythonCoverageTests(unittest.TestCase):
    def test_exclusive_fixed_version(self):
        entry = {"version": "3.14.0", "lessThan": "3.14.10", "status": "affected"}
        self.assertEqual(scanner.ranges("3.14.9", [entry]), "affected")
        self.assertEqual(scanner.ranges("3.14.10", [entry]), "out-of-range")

    def test_expat_inclusive_affected_version(self):
        entry = {"version": "0", "lessThanOrEqual": "2.9.0", "status": "affected"}
        self.assertEqual(scanner.ranges("2.9.0", [entry]), "affected")
        self.assertEqual(scanner.ranges("2.10.0", [entry]), "out-of-range")

    def test_prerelease_bound_and_unknown_range(self):
        entry = {"version": "0", "lessThan": "3.16.0a2", "status": "affected"}
        self.assertEqual(scanner.ranges("3.14.10", [entry]), "affected")
        self.assertIsNone(scanner.ranges("3.14.10", [dict(entry, lessThan="3.*")]))
        self.assertIsNone(scanner.ranges("3.14.10", [dict(entry, changes=[{}])]))

    def test_system_package_inventory_requires_exact_versions(self):
        apk = dict.fromkeys(scanner.SYSTEM_PACKAGES, "1-r0")
        inventory = dict(implementation="cpython", cpython="3.14.10", expat="2.9.0", pip_installed=False, system_apk=apk,
                         binary_sha256="a" * 64, expat_module_sha256="b" * 64)
        packages = [{"Name": name, "Version": version} for name, version in apk.items()]
        report = {"Results": [{"Type": "alpine", "Packages": packages}]}
        scanner.check_coverage(inventory, report)
        packages[0]["Version"] = "1-r1"
        with self.assertRaisesRegex(ValueError, "linked Alpine libraries"):
            scanner.check_coverage(inventory, report)

    def test_psf_only_indexes_thread_titles(self):
        parser = scanner.AnnouncementTitles()
        parser.feed('<a class="thread-title" href="/thread/id/">[CVE-2026-115557] Release</a>'
                    '<p>CVE-2026-114583</p>')
        self.assertEqual(parser.titles, ["[CVE-2026-115557] Release"])
