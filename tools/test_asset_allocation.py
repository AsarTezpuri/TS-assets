"""Durable asset-ID allocation schema and reconciliation checks."""
import json
import shutil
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


    def _allocation_document(self, **overrides):
        entry = {
            "scope": {"kind": "story", "story_code": "th.fu.mo.ni"},
            "purpose_code": "bg",
            "file_type_code": "img",
            "upload_date_local": "2026-12-29",
            "last_issued_serial": 2,
            "last_issued_at": "2026-12-29T10:00:00+05:30",
            "last_operation_id": "op-00000001",
            "created_at": "2026-12-29T09:00:00+05:30",
            "updated_at": "2026-12-29T10:00:00+05:30",
            "revision": 1,
        }
        entry.update(overrides)
        return {
            "schema_version": 1, "project_id": "talesmith", "revision": 1,
            "created_at": "2026-12-29T09:00:00+05:30",
            "updated_at": "2026-12-29T10:00:00+05:30",
            "allocations": [entry],
        }

    def test_duplicate_allocation_scopes_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state = root / "registry/state"
            state.mkdir(parents=True)
            document = self._allocation_document()
            document["allocations"].append(dict(document["allocations"][0]))
            (state / "asset-id-allocations.json").write_text(json.dumps(document), encoding="utf-8")
            errors = validate_registry.validate_allocation_reconciliation(root, {"project_id": "talesmith"})
            self.assertTrue(any("duplicate allocation scope" in error for error in errors), errors)

    def test_allocation_timestamps_must_be_aware_and_chronological(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state = root / "registry/state"
            state.mkdir(parents=True)
            document = self._allocation_document(
                last_issued_at="2026-12-29T10:00:00",
                created_at="2026-12-29T11:00:00+05:30",
                updated_at="2026-12-29T10:00:00+05:30",
            )
            (state / "asset-id-allocations.json").write_text(json.dumps(document), encoding="utf-8")
            errors = validate_registry.validate_allocation_reconciliation(root, {"project_id": "talesmith"})
            self.assertTrue(any("last_issued_at must be timezone-aware" in error for error in errors), errors)
            self.assertTrue(any("updated_at cannot precede created_at" in error for error in errors), errors)

    def test_allocation_state_without_registration_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state = root / "registry/state"
            state.mkdir(parents=True)
            (state / "asset-id-allocations.json").write_text(
                json.dumps(self._allocation_document()), encoding="utf-8"
            )
            errors = validate_registry.validate_allocation_reconciliation(root, None)
            self.assertTrue(any("allocation state exists without project registration" in error for error in errors), errors)

    def test_allocation_project_identity_must_match_registration(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state = root / "registry/state"
            state.mkdir(parents=True)
            (state / "asset-id-allocations.json").write_text(
                json.dumps(self._allocation_document()), encoding="utf-8"
            )
            errors = validate_registry.validate_allocation_reconciliation(root, {"project_id": "other-project"})
            self.assertTrue(any("project_id conflicts with project registration" in error for error in errors), errors)

    def test_record_without_matching_allocation_scope_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state = root / "registry/state"
            records = root / "registry/records/2026/12"
            state.mkdir(parents=True)
            records.mkdir(parents=True)
            (state / "asset-id-allocations.json").write_text(
                json.dumps(self._allocation_document()), encoding="utf-8"
            )
            record = {
                "asset_id": "ts-th.fu.mo.ni-bg-img-2912.0002",
                "scope": {"kind": "story", "story_code": "different.story"},
                "purpose_code": "bg", "file_type_code": "img",
                "upload_date_local": "2026-12-29",
            }
            (records / "record.json").write_text(json.dumps(record), encoding="utf-8")
            errors = validate_registry.validate_allocation_reconciliation(root, {"project_id": "talesmith"})
            self.assertTrue(any("no durable allocation entry" in error for error in errors), errors)

    def test_invalid_allocation_state_instance_fails_schema_validation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state = root / "registry/state"
            state.mkdir(parents=True)
            shutil.copyfile(
                ROOT / "registry/state/asset-id-allocations.schema.json",
                state / "asset-id-allocations.schema.json",
            )
            (state / "asset-id-allocations.json").write_text(
                json.dumps({"schema_version": 1, "project_id": "talesmith", "allocations": []}),
                encoding="utf-8",
            )
            # The schema file is also required by the validator and is discovered as a schema,
            # while the allocation document must satisfy its required revision/timestamp fields.
            errors = validate_registry.validate_state_documents(root)
            self.assertTrue(any("revision" in error or "created_at" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
