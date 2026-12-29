"""Positive and negative tests for the TS-assets read-only validator."""
import hashlib
import json
import shutil
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tools import validate_registry

ROOT = Path(__file__).resolve().parents[1]
ASSET_ID = "ts-th.fu.mo.ni-bg-img-2912.0001"


def record_for(root: Path) -> dict:
    payload = b"png"
    return {
        "schema_version": 1,
        "asset_id": ASSET_ID,
        "project_id": "talesmith",
        "scope": {"kind": "story", "story_code": "th.fu.mo.ni"},
        "purpose_code": "bg",
        "file_type_code": "img",
        "original_filename": "sample.png",
        "stored_filename": ASSET_ID + ".png",
        "mime_type": "image/png",
        "extension": ".png",
        "size_bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "uploaded_at": "2026-12-29T10:00:00+05:30",
        "upload_date_local": "2026-12-29",
        "original_created_at": None,
        "repository_path": f"assets/2026/12/29/{ASSET_ID}.png",
        "preview_path": None,
        "status": "active",
        "duplicate": {"exact_group_id": None, "similarity_review": "not_reviewed"},
        "dependencies": [],
        "operation_id": "op-00000001",
        "created_at": "2026-12-29T10:00:00+05:30",
        "updated_at": "2026-12-29T10:00:00+05:30",
        "revision": 1,
        "preview_size_bytes": None,
        "preview_sha256": None,
    }


class RegistryValidationTests(unittest.TestCase):
    def test_all_schema_families_are_valid(self):
        self.assertEqual(validate_registry.validate_schema_documents(ROOT), [])

    def test_empty_production_state_is_allowed(self):
        errors, registration = validate_registry.validate_registration_invariants(ROOT)
        self.assertEqual(errors, [])
        self.assertIsNone(registration)

    def test_nested_date_sharded_record_is_discovered_and_validated(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            schema_dir = root / "registry/schemas"
            records_dir = root / "registry/records/2026/12"
            schema_dir.mkdir(parents=True)
            records_dir.mkdir(parents=True)
            shutil.copyfile(ROOT / "registry/schemas/asset-record.schema.json",
                            schema_dir / "asset-record.schema.json")
            record = record_for(root)
            (records_dir / f"{ASSET_ID}.json").write_text(json.dumps(record), encoding="utf-8")
            self.assertEqual(validate_registry.validate_records(root), [])

    def test_wrong_nested_record_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            schema_dir = root / "registry/schemas"
            records_dir = root / "registry/records/2026/11"
            schema_dir.mkdir(parents=True)
            records_dir.mkdir(parents=True)
            shutil.copyfile(ROOT / "registry/schemas/asset-record.schema.json",
                            schema_dir / "asset-record.schema.json")
            record = record_for(root)
            (records_dir / f"{ASSET_ID}.json").write_text(json.dumps(record), encoding="utf-8")
            errors = validate_registry.validate_records(root)
            self.assertTrue(any("non-canonical record path" in error for error in errors), errors)

    def test_duplicate_asset_ids_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            schema_dir = root / "registry/schemas"
            records_dir = root / "registry/records/2026/12"
            schema_dir.mkdir(parents=True)
            records_dir.mkdir(parents=True)
            shutil.copyfile(ROOT / "registry/schemas/asset-record.schema.json",
                            schema_dir / "asset-record.schema.json")
            record = record_for(root)
            for filename in (f"{ASSET_ID}.json", "duplicate.json"):
                (records_dir / filename).write_text(json.dumps(record), encoding="utf-8")
            errors = validate_registry.validate_records(root)
            self.assertTrue(any("duplicate Asset ID" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
