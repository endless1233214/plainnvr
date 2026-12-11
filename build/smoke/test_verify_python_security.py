import importlib.util
from pathlib import Path
import unittest

# The final interpreter is qualified separately. These fixtures exercise policy without building it.
path = Path(__file__).with_name("verify-python-security.py")
spec = importlib.util.spec_from_file_location("verify_python_security", path)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class ExpatGateTests(unittest.TestCase):
    def test_patched_system_requires_corrected_and_linked_candidate(self):
        features = {"sizeof(XML_Char)": 1, "XML_GE": 0}
        self.assertEqual(gate.verify_expat("base", "patched-system", (2, 9, 0), features, None),
                         {"xml_ge": True, "xml_unicode": False, "xml_char_bytes": 1})
        with self.assertRaisesRegex(SystemExit, "Expat >= 2.11.0"):
            gate.verify_expat("candidate", "patched-system", (2, 9, 0), features, None)
        with self.assertRaisesRegex(SystemExit, "load the reviewed patched system Expat"):
            gate.verify_expat("candidate", "patched-system", (2, 11, 0), features, None)
        gate.verify_expat("candidate", "patched-system", (2, 11, 0), features, "linked-hash")

    def test_compile_feature_presence_decides_cve_2026_137951(self):
        unicode_only = {"sizeof(XML_Char)": 2, "XML_UNICODE": 0}
        with self.assertRaisesRegex(SystemExit, "CVE-2026-137951"):
            gate.verify_expat("candidate", "official", (2, 11, 0), unicode_only, None)
        result = gate.verify_expat("candidate", "official", (2, 11, 0),
                                   unicode_only | {"XML_GE": 0}, None)
        self.assertEqual(result, {"xml_ge": True, "xml_unicode": True, "xml_char_bytes": 2})
        result = gate.verify_expat("candidate", "official", (2, 11, 0), {"sizeof(XML_Char)": 1}, None)
        self.assertEqual(result, {"xml_ge": False, "xml_unicode": False, "xml_char_bytes": 1})

    def test_unknown_caller_and_inconsistent_features_are_rejected(self):
        with self.assertRaisesRegex(SystemExit, "base or candidate"):
            gate.verify_expat("unknown", "official", (2, 11, 0), {"sizeof(XML_Char)": 1}, None)
        with self.assertRaisesRegex(SystemExit, "consistent XML character"):
            gate.verify_expat("candidate", "official", (2, 11, 0), {"sizeof(XML_Char)": 2}, None)


if __name__ == "__main__":
    unittest.main()
