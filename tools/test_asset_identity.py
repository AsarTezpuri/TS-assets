"""Asset identifier grammar and registry identity checks."""
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from tools import validate_registry
from tools.test_validate_registry import record_for

ROOT = Path(__file__).resolve().parents[1]
ASSET_ID = validate_registry.ASSET_ID


class AssetIdentityTests(unittest.TestCase):
    def test_asset_id_examples_follow_canonical_grammar(self):
        valid = ("ts-th.fu.mo.ni-bg-img-2912.0001", "ts-sh-bg-img-0101.0001")
        invalid = (
            "TS-th.fu-mo-ni-bg-img-2912.0001",
            "ts-th.fu.mo-ni-bg-img-3213.0001",
            "ts-th.fu.mo-ni-bg-img-2912.1",
        )
        for value in valid:
            self.assertIsNotNone(ASSET_ID.fullmatch(value), value)
        for value in invalid:
            self.assertIsNone(ASSET_ID.fullmatch(value), value)

    def _validate_record(self, record: dict) -> list[str]:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            schema_dir = root / "registry/schemas"
            records_dir = root / "registry/records/2026/12"
            schema_dir.mkdir(parents=True)
            records_dir.mkdir(parents=True)
            shutil.copyfile(ROOT / "registry/schemas/asset-record.schema.json",
                            schema_dir / "asset-record.schema.json")
            (records_dir / f"{record['asset_id']}.json").write_text(json.dumps(record), encoding="utf-8")
            return validate_registry.validate_records(root)

    def test_zero_serial_is_rejected(self):
        record = record_for(ROOT)
        record["asset_id"] = "ts-th.fu.mo.ni-bg-img-2912.0000"
        record["stored_filename"] = record["asset_id"] + ".png"
        record["repository_path"] = f"assets/2026/12/29/{record['asset_id']}.png"
        errors = self._validate_record(record)
        self.assertTrue(any("serial must start at 0001" in error for error in errors), errors)

    def test_impossible_calendar_date_in_asset_id_is_rejected(self):
        record = record_for(ROOT)
        record["asset_id"] = "ts-th.fu.mo.ni-bg-img-3104.0001"
        record["stored_filename"] = record["asset_id"] + ".png"
        record["repository_path"] = f"assets/2026/12/29/{record['asset_id']}.png"
        errors = self._validate_record(record)
        self.assertTrue(any("impossible DDMM date" in error for error in errors), errors)

    def test_shared_scope_requires_sh_marker(self):
        record = record_for(ROOT)
        record["scope"]["kind"] = "shared"
        errors = self._validate_record(record)
        self.assertTrue(any("shared scope must use sh" in error for error in errors), errors)

    def test_existing_record_filenames_are_unique_recursively(self):
        root = ROOT / "registry" / "records"
        names = [p.name for p in root.rglob("*.json")]
        self.assertEqual(len(names), len(set(names)))


if __name__ == "__main__":
    unittest.main()
