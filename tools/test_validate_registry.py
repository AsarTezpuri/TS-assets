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

    def test_registered_project_code_and_timezone_are_cross_checked(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            schema_dir = root / "registry/schemas"
            records_dir = root / "registry/records/2026/12"
            schema_dir.mkdir(parents=True)
            records_dir.mkdir(parents=True)
            shutil.copyfile(ROOT / "registry/schemas/asset-record.schema.json",
                            schema_dir / "asset-record.schema.json")
            record = record_for(root)
            record["uploaded_at"] = "2026-12-28T18:00:00+00:00"
            (records_dir / f"{ASSET_ID}.json").write_text(json.dumps(record), encoding="utf-8")
            errors = validate_registry.validate_records(root, "Asia/Kolkata", "wrong")
            self.assertTrue(any("project segment" in error for error in errors), errors)
            self.assertTrue(any("project timezone" in error for error in errors), errors)

    def test_shared_scope_marker_and_zero_serial_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            schema_dir = root / "registry/schemas"
            records_dir = root / "registry/records/2026/12"
            schema_dir.mkdir(parents=True)
            records_dir.mkdir(parents=True)
            shutil.copyfile(ROOT / "registry/schemas/asset-record.schema.json",
                            schema_dir / "asset-record.schema.json")
            record = record_for(root)
            record["asset_id"] = "ts-th.fu.mo.ni-bg-img-2912.0000"
            record["stored_filename"] = record["asset_id"] + ".png"
            record["repository_path"] = f"assets/2026/12/29/{record['asset_id']}.png"
            record["scope"]["kind"] = "shared"
            (records_dir / f"{record['asset_id']}.json").write_text(json.dumps(record), encoding="utf-8")
            errors = validate_registry.validate_records(root)
            self.assertTrue(any("serial must start at 0001" in error for error in errors), errors)
            self.assertTrue(any("shared scope must use sh" in error for error in errors), errors)

    def test_record_chronology_is_monotonic(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            schema_dir = root / "registry/schemas"
            records_dir = root / "registry/records/2026/12"
            schema_dir.mkdir(parents=True)
            records_dir.mkdir(parents=True)
            shutil.copyfile(ROOT / "registry/schemas/asset-record.schema.json",
                            schema_dir / "asset-record.schema.json")
            record = record_for(root)
            record["updated_at"] = "2026-12-28T10:00:00+05:30"
            (records_dir / f"{ASSET_ID}.json").write_text(json.dumps(record), encoding="utf-8")
            errors = validate_registry.validate_records(root)
            self.assertTrue(any("updated_at cannot precede created_at" in error for error in errors), errors)

    def test_audit_gap_is_reported_as_warning_not_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            records = root / "registry/records/2026/12"
            records.mkdir(parents=True)
            (records / "record.json").write_text(
                json.dumps({"operation_id": "op-00000001", "project_id": "talesmith"}),
                encoding="utf-8",
            )
            errors, warnings = validate_registry.validate_cross_document_consistency(root, {}, {}, {})
            self.assertEqual(errors, [])
            self.assertTrue(any("audit gap" in warning for warning in warnings), warnings)
            self.assertTrue(any("operation evidence gap" in warning for warning in warnings), warnings)

    def test_orphaned_audit_evidence_is_reported_without_recreating_records(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            errors, warnings = validate_registry.validate_cross_document_consistency(
                root, None, {"op-00000001": [{"event_id": "event-0001"}]}, {}
            )
            self.assertEqual(errors, [])
            self.assertTrue(any("orphaned audit evidence" in warning for warning in warnings), warnings)

    def test_distinct_audit_checkpoints_are_allowed_but_duplicates_conflict(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            records = root / "registry/records/2026/12"
            records.mkdir(parents=True)
            (records / "record.json").write_text(
                json.dumps({"operation_id": "op-00000001", "project_id": "talesmith"}),
                encoding="utf-8",
            )
            distinct = {
                "op-00000001": [
                    {"event_id": "event-0001", "project_id": "talesmith", "event_type": "upload_started", "outcome": "accepted"},
                    {"event_id": "event-0002", "project_id": "talesmith", "event_type": "upload_verified", "outcome": "success"},
                ]
            }
            errors, _ = validate_registry.validate_cross_document_consistency(
                root, None, distinct, {"op-00000001": {"project_id": "talesmith"}}
            )
            self.assertEqual(errors, [])
            duplicate = {"op-00000001": [distinct["op-00000001"][0], distinct["op-00000001"][0]]}
            errors, _ = validate_registry.validate_cross_document_consistency(
                root, None, duplicate, {"op-00000001": {"project_id": "talesmith"}}
            )
            self.assertTrue(any("repeated indistinguishable audit checkpoint" in error for error in errors), errors)

    def test_registration_identity_timezone_paths_and_quota_are_enforced(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state = root / "registry/state"
            state.mkdir(parents=True)
            required = (
                "assets", "previews", "registry/records", "registry/indexes",
                "registry/state", "audit", "operations/envelopes",
            )
            for relative in required:
                (root / relative).mkdir(parents=True, exist_ok=True)
            registration = {
                "schema_version": 1,
                "project_id": "talesmith",
                "project_code": "ts",
                "repository_owner": "wrong-owner",
                "repository_name": "TS-assets",
                "default_branch": "main",
                "required_paths": list(required),
                "quota_policy": {
                    "hard_limit_bytes": 800000000,
                    "warning_thresholds_bytes": [700000000, 750000000],
                },
                "timezone": "Not/A-Timezone",
                "allowed_purpose_codes": ["bg"],
                "allowed_file_type_codes": ["img"],
                "status": "active",
                "created_at": "2026-12-29T10:00:00+05:30",
                "updated_at": "2026-12-29T10:00:00+05:30",
            }
            (state / "project-registration.json").write_text(json.dumps(registration), encoding="utf-8")
            errors, _ = validate_registry.validate_registration_invariants(root)
            self.assertTrue(any("repository_owner" in error for error in errors), errors)
            self.assertTrue(any("IANA timezone" in error for error in errors), errors)

    def test_multiple_audit_events_per_operation_are_valid_and_event_ids_unique(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            audit_schema = root / "audit/schemas"
            operation_schema = root / "operations/schemas"
            audit_dir = root / "audit/2026/12"
            envelope_dir = root / "operations/envelopes"
            for folder in (audit_schema, operation_schema, audit_dir, envelope_dir):
                folder.mkdir(parents=True)
            shutil.copyfile(ROOT / "audit/schemas/audit-event.schema.json",
                            audit_schema / "audit-event.schema.json")
            shutil.copyfile(ROOT / "operations/schemas/operation-envelope.schema.json",
                            operation_schema / "operation-envelope.schema.json")
            base_event = {
                "schema_version": 1,
                "project_id": "talesmith",
                "occurred_at": "2026-12-29T10:00:00+05:30",
                "actor_id": "host-actor",
                "operation_id": "op-00000001",
                "outcome": "success",
                "summary": "verified checkpoint",
                "evidence_references": [],
            }
            for event_id, event_type in (("event-0001", "upload_started"), ("event-0002", "upload_verified")):
                event = dict(base_event, event_id=event_id, event_type=event_type)
                (audit_dir / f"{event_id}.json").write_text(json.dumps(event), encoding="utf-8")
            envelope = {
                "schema_version": 1,
                "operation_id": "op-00000001",
                "project_id": "talesmith",
                "operation_type": "upload",
                "actor_id": "host-actor",
                "created_at": "2026-12-29T10:00:00+05:30",
                "updated_at": "2026-12-29T10:00:00+05:30",
                "status": "audit_committed",
                "revision": 1,
                "evidence_references": [],
            }
            (envelope_dir / "op-00000001.json").write_text(json.dumps(envelope), encoding="utf-8")
            errors, audits, operations = validate_registry.validate_evidence_documents(root)
            self.assertEqual(errors, [])
            self.assertEqual(len(audits["op-00000001"]), 2)
            self.assertIn("op-00000001", operations)

    def test_duplicate_event_id_across_audit_shards_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "audit/schemas").mkdir(parents=True)
            for year, month, event_time in (
                ("2026", "12", "2026-12-29T10:00:00+05:30"),
                ("2027", "01", "2027-01-01T10:00:00+05:30"),
            ):
                folder = root / "audit" / year / month
                folder.mkdir(parents=True)
                event = {
                    "schema_version": 1,
                    "event_id": "event-0001",
                    "project_id": "talesmith",
                    "event_type": "checkpoint",
                    "occurred_at": event_time,
                    "actor_id": "host-actor",
                    "operation_id": "op-00000001",
                    "outcome": "success",
                    "summary": "checkpoint recorded",
                    "evidence_references": [],
                }
                (folder / "event-0001.json").write_text(json.dumps(event), encoding="utf-8")
            shutil.copyfile(ROOT / "audit/schemas/audit-event.schema.json",
                            root / "audit/schemas/audit-event.schema.json")
            (root / "operations/schemas").mkdir(parents=True)
            shutil.copyfile(ROOT / "operations/schemas/operation-envelope.schema.json",
                            root / "operations/schemas/operation-envelope.schema.json")
            errors, _, _ = validate_registry.validate_evidence_documents(root)
            self.assertTrue(any("duplicate event_id" in error for error in errors), errors)

    def test_distinct_asset_ids_cannot_claim_same_binary_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            schema_dir = root / "registry/schemas"
            records_dir = root / "registry/records/2026/12"
            schema_dir.mkdir(parents=True)
            records_dir.mkdir(parents=True)
            shutil.copyfile(ROOT / "registry/schemas/asset-record.schema.json",
                            schema_dir / "asset-record.schema.json")
            first = record_for(root)
            second = record_for(root)
            second["asset_id"] = "ts-th.fu.mo.ni-bg-img-2912.0002"
            second["stored_filename"] = second["asset_id"] + ".png"
            # Deliberately reuse the first record's primary path to exercise collision detection.
            (records_dir / f"{first['asset_id']}.json").write_text(json.dumps(first), encoding="utf-8")
            (records_dir / f"{second['asset_id']}.json").write_text(json.dumps(second), encoding="utf-8")
            errors = validate_registry.validate_records(root)
            self.assertTrue(any("duplicate path claim" in error for error in errors), errors)


    def test_unknown_dependency_kind_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            schema_dir = root / "registry/schemas"
            records_dir = root / "registry/records/2026/12"
            schema_dir.mkdir(parents=True)
            records_dir.mkdir(parents=True)
            shutil.copyfile(ROOT / "registry/schemas/asset-record.schema.json",
                            schema_dir / "asset-record.schema.json")
            record = record_for(root)
            record["dependencies"] = [{"kind": "unknown-kind", "reference_id": "ts-th.fu.mo.ni-bg-img-2912.0002"}]
            (records_dir / f"{ASSET_ID}.json").write_text(json.dumps(record), encoding="utf-8")
            errors = validate_registry.validate_records(root)
            self.assertTrue(any("kind" in error for error in errors), errors)

    def test_unresolved_blocking_dependency_is_rejected(self):
        record = record_for(Path("."))
        record["dependencies"] = [
            {"kind": "blocking", "reference_id": "ts-th.fu.mo.ni-bg-img-2912.0002"}
        ]
        errors = validate_registry.validate_dependency_graph([(Path("record.json"), record)])
        self.assertTrue(any("unresolved blocking dependency" in error for error in errors), errors)

    def test_informational_and_external_dependencies_do_not_require_local_targets(self):
        record = record_for(Path("."))
        record["dependencies"] = [
            {"kind": "informational", "reference_id": "external-note-01"},
            {"kind": "external", "reference_id": "remote-project-asset-01"},
        ]
        self.assertEqual(validate_registry.validate_dependency_graph([(Path("record.json"), record)]), [])

    def test_blocking_dependency_cycle_is_rejected(self):
        first = record_for(Path("."))
        second = record_for(Path("."))
        second["asset_id"] = "ts-th.fu.mo.ni-bg-img-2912.0002"
        first["dependencies"] = [{"kind": "blocking", "reference_id": second["asset_id"]}]
        second["dependencies"] = [{"kind": "blocking", "reference_id": first["asset_id"]}]
        errors = validate_registry.validate_dependency_graph([
            (Path("first.json"), first), (Path("second.json"), second)
        ])
        self.assertTrue(any("blocking dependency cycle detected" in error for error in errors), errors)

    def test_duplicate_and_self_referential_dependencies_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            schema_dir = root / "registry/schemas"
            records_dir = root / "registry/records/2026/12"
            schema_dir.mkdir(parents=True)
            records_dir.mkdir(parents=True)
            shutil.copyfile(ROOT / "registry/schemas/asset-record.schema.json",
                            schema_dir / "asset-record.schema.json")
            record = record_for(root)
            record["dependencies"] = [
                {"kind": "blocking", "reference_id": "ts-th.fu.mo.ni-bg-img-2912.0002"},
                {"kind": "blocking", "reference_id": "ts-th.fu.mo.ni-bg-img-2912.0002"},
                {"kind": "blocking", "reference_id": ASSET_ID},
            ]
            (records_dir / f"{ASSET_ID}.json").write_text(json.dumps(record), encoding="utf-8")
            errors = validate_registry.validate_records(root)
            self.assertTrue(any("duplicate dependency reference" in error for error in errors), errors)
            self.assertTrue(any("asset cannot depend on itself" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
