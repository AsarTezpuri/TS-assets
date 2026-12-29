"""Durable asset-ID allocation schema and reconciliation checks."""
import json
import tempfile
import unittest
from pathlib import Path

from tools import validate_registry

ROOT = Path(__file__).resolve().parents[1]


class AssetAllocationTests(unittest.TestCase):
    def test_allocation_state_schema_is_json_schema(self):
        path = ROOT / "registry" / "state" / "asset-id-allocations.schema.json"
        schema = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(schema.get("type"), "object")
        self.assertIn("$schema", schema)
        self.assertIn("properties", schema)

    def test_project_registration_schema_is_json_schema(self):
        path = ROOT / "registry" / "state" / "project-registration.schema.json"
        schema = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(schema.get("type"), "object")
        self.assertIn("$schema", schema)

    def test_high_water_mark_must_cover_every_issued_serial(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state = root / "registry/state"
            records = root / "registry/records/2026/12"
            state.mkdir(parents=True)
            records.mkdir(parents=True)
            allocation = {
                "project_id": "talesmith",
                "allocations": [{
                    "scope": {"kind": "story", "story_code": "th.fu.mo.ni"},
                    "purpose_code": "bg",
                    "file_type_code": "img",
                    "upload_date_local": "2026-12-29",
                    "last_issued_serial": 1,
                    "last_issued_at": "2026-12-29T10:00:00+05:30",
                    "last_operation_id": "op-00000001",
                    "created_at": "2026-12-29T10:00:00+05:30",
                    "updated_at": "2026-12-29T10:00:00+05:30",
                    "revision": 1,
                }],
            }
            (state / "asset-id-allocations.json").write_text(json.dumps(allocation), encoding="utf-8")
            record = {
                "asset_id": "ts-th.fu.mo.ni-bg-img-2912.0002",
                "scope": {"kind": "story", "story_code": "th.fu.mo.ni"},
                "purpose_code": "bg",
                "file_type_code": "img",
                "upload_date_local": "2026-12-29",
            }
            (records / "ts-th.fu.mo.ni-bg-img-2912.0002.json").write_text(
                json.dumps(record), encoding="utf-8"
            )
            registration = {"project_id": "talesmith"}
            errors = validate_registry.validate_allocation_reconciliation(root, registration)
            self.assertTrue(any("high-water mark is below issued serial" in error for error in errors), errors)

    def test_higher_high_water_mark_is_allowed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state = root / "registry/state"
            records = root / "registry/records/2026/12"
            state.mkdir(parents=True)
            records.mkdir(parents=True)
            allocation = {
                "project_id": "talesmith",
                "allocations": [{
                    "scope": {"kind": "story", "story_code": "th.fu.mo.ni"},
                    "purpose_code": "bg",
                    "file_type_code": "img",
                    "upload_date_local": "2026-12-29",
                    "last_issued_serial": 9,
                    "last_issued_at": "2026-12-29T10:00:00+05:30",
                    "last_operation_id": "op-00000001",
                    "created_at": "2026-12-29T10:00:00+05:30",
                    "updated_at": "2026-12-29T10:00:00+05:30",
                    "revision": 1,
                }],
            }
            (state / "asset-id-allocations.json").write_text(json.dumps(allocation), encoding="utf-8")
            record = {
                "asset_id": "ts-th.fu.mo.ni-bg-img-2912.0002",
                "scope": {"kind": "story", "story_code": "th.fu.mo.ni"},
                "purpose_code": "bg",
                "file_type_code": "img",
                "upload_date_local": "2026-12-29",
            }
            (records / "record.json").write_text(json.dumps(record), encoding="utf-8")
            errors = validate_registry.validate_allocation_reconciliation(root, {"project_id": "talesmith"})
            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
