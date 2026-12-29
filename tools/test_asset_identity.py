"""Asset identifier grammar and registry identity checks."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSET_ID = re.compile(r"^[a-z0-9]+-(?:sh|[a-z]{2}(?:\.[a-z]{2})*)-[a-z]{2}-[a-z]{3}-(?:0[1-9]|[12][0-9]|3[01])(?:0[1-9]|1[0-2])\.[0-9]{4,}$")


class AssetIdentityTests(unittest.TestCase):
    def test_asset_id_examples_follow_canonical_grammar(self):
        valid = ("ts-th.fu.mo.ni-bg-img-2912.0001", "ts-sh-sh-bg-img-0101.0001")
        invalid = ("TS-th.fu-mo-ni-bg-img-2912.0001", "ts-th.fu.mo-ni-bg-img-3213.0001", "ts-th.fu.mo-ni-bg-img-2912.1")
        for value in valid:
            self.assertRegex(value, ASSET_ID)
        for value in invalid:
            self.assertNotRegex(value, ASSET_ID)

    def test_existing_record_filenames_are_unique(self):
        root = ROOT / "registry" / "records"
        names = [p.name for p in root.glob("*.json")]
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
