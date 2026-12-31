"""Positive and negative tests for the ResourceMason-TS read-only validator."""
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



def lifecycle_object(role: str, result: str, source="assets/source.bin", destination="assets/target.bin") -> dict:
    absent = result == "intentionally_absent"
    return {
        "role": role, "result": result,
        "provider_id": None if absent else "github-content",
        "object_path": None if absent else (source if result == "absent_verified" else destination),
        "source_path": None if absent else source,
        "destination_path": None if absent or result == "absent_verified" else destination,
        "byte_length": None if absent else 3,
        "sha256": None if absent else hashlib.sha256(b"png").hexdigest(),
        "verification_method": "not_applicable" if absent else "authenticated_exact_object_lookup",
        "verified_at": "2026-12-29T10:00:00+05:30",
        "provider_response_reference": "not_applicable" if absent else "response-0001",
    }


def lifecycle_envelope(record: dict, status="remote_verified", transition="trash_to_active") -> dict:
    from_status, to_status = {
        "active_to_trash": ("active", "trash"),
        "trash_to_active": ("trash", "active"),
        "trash_to_permanently_deleted": ("trash", "permanently_deleted"),
    }[transition]
    evidence = {
        "schema_version": 1, "project_id": "talesmith",
        "operation_id": "op-lifecycle-0001", "asset_id": record["asset_id"],
        "transition": transition, "from_status": from_status, "to_status": to_status,
        "expected_asset_revision": record["revision"],
        "request_fingerprint": hashlib.sha256(b"request").hexdigest(), "reason": "test lifecycle operation",
        "approval": None,
        "objects": [
            lifecycle_object("original", "absent_verified" if transition == "trash_to_permanently_deleted" else "present_verified"),
            lifecycle_object("preview", "intentionally_absent" if record.get("preview_path") is None else
                             ("absent_verified" if transition == "trash_to_permanently_deleted" else "present_verified")),
        ],
    }
    return {
        "schema_version": 1, "operation_id": "op-lifecycle-0001",
        "project_id": "talesmith", "operation_type": "lifecycle",
        "actor_id": "trusted-host", "created_at": "2026-12-29T10:00:00+05:30",
        "updated_at": "2026-12-29T10:00:00+05:30", "status": status,
        "revision": 1, "evidence_references": [], "lifecycle_evidence": evidence,
    }



def bulk_manifest_for(targets: list[dict], transition="trash_to_active") -> dict:
    payload = {
        "schema_version": 1, "manifest_id": "manifest-0001",
        "project_id": "talesmith", "transition": transition,
        "created_at": "2026-12-29T10:00:00+05:30",
        "target_count": len(targets), "target_assets": sorted(targets, key=lambda x: x["asset_id"]),
        "dependency_snapshot": [],
    }
    payload["manifest_digest"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return payload



def bulk_result_for(manifest: dict, entries: list[dict], execution_state="completed", aggregate_outcome="success") -> dict:
    return {
        "schema_version": 1, "manifest_id": manifest["manifest_id"],
        "manifest_digest": manifest["manifest_digest"], "project_id": manifest["project_id"],
        "execution_state": execution_state, "aggregate_outcome": aggregate_outcome,
        "created_at": "2026-12-29T10:00:00+05:30",
        "updated_at": "2026-12-29T10:05:00+05:30",
        "revision": 2, "target_count": manifest["target_count"], "asset_results": entries,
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
                "registry/state", "audit", "operations/envelopes", "operations/manifests", "operations/bulk-results",
            )
            for relative in required:
                (root / relative).mkdir(parents=True, exist_ok=True)
            registration = {
                "schema_version": 1,
                "project_id": "talesmith",
                "project_code": "ts",
                "repository_owner": "wrong-owner",
                "repository_name": "ResourceMason-TS",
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


    def test_lifecycle_evidence_schema_is_valid(self):
        from jsonschema import Draft202012Validator
        schema = json.loads((ROOT / "operations/schemas/lifecycle-evidence.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        record = record_for(Path("."))
        record["status"] = "trash"
        envelope = lifecycle_envelope(record)
        Draft202012Validator(schema).validate(envelope["lifecycle_evidence"])

    def test_direct_active_to_permanent_deletion_is_rejected_by_schema(self):
        from jsonschema import Draft202012Validator, ValidationError
        schema = json.loads((ROOT / "operations/schemas/lifecycle-evidence.schema.json").read_text(encoding="utf-8"))
        evidence = lifecycle_envelope(record_for(Path(".")))["lifecycle_evidence"]
        evidence["transition"] = "trash_to_permanently_deleted"
        evidence["from_status"] = "active"
        evidence["to_status"] = "permanently_deleted"
        with self.assertRaises(ValidationError):
            Draft202012Validator(schema).validate(evidence)

    def test_permanent_deletion_requires_approved_creator_evidence(self):
        from jsonschema import Draft202012Validator, ValidationError
        schema = json.loads((ROOT / "operations/schemas/lifecycle-evidence.schema.json").read_text(encoding="utf-8"))
        record = record_for(Path("."))
        record["status"] = "trash"
        evidence = lifecycle_envelope(record, transition="trash_to_permanently_deleted")["lifecycle_evidence"]
        with self.assertRaises(ValidationError):
            Draft202012Validator(schema).validate(evidence)
        evidence["approval"] = {
            "approval_id": "approval-0001", "project_id": "talesmith",
            "asset_id": record["asset_id"], "operation_id": evidence["operation_id"],
            "transition": "trash_to_permanently_deleted",
            "approver_identity": {"issuer": "https://identity.example", "subject": "creator-1"},
            "decision": "approved", "approved_at": "2026-12-29T10:00:00+05:30",
            "scope": "exact_asset_operation", "integrity_reference": "sha256:approval-proof",
        }
        Draft202012Validator(schema).validate(evidence)

    def test_lifecycle_consistency_blocks_active_and_trash_dependents(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            schema_dir = root / "operations/schemas"
            records_dir = root / "registry/records/2026/12"
            schema_dir.mkdir(parents=True)
            records_dir.mkdir(parents=True)
            shutil.copyfile(ROOT / "operations/schemas/lifecycle-evidence.schema.json",
                            schema_dir / "lifecycle-evidence.schema.json")
            target = record_for(root)
            target["status"] = "active"
            dependent = record_for(root)
            dependent["asset_id"] = "ts-th.fu.mo.ni-bg-img-2912.0002"
            dependent["stored_filename"] = dependent["asset_id"] + ".png"
            dependent["repository_path"] = f"assets/2026/12/29/{dependent['asset_id']}.png"
            dependent["dependencies"] = [{"kind": "blocking", "reference_id": target["asset_id"]}]
            (records_dir / f"{target['asset_id']}.json").write_text(json.dumps(target), encoding="utf-8")
            (records_dir / f"{dependent['asset_id']}.json").write_text(json.dumps(dependent), encoding="utf-8")
            envelope = lifecycle_envelope(target, transition="active_to_trash")
            errors = validate_registry.validate_lifecycle_consistency(root, {"project_id": "talesmith"}, {}, {envelope["operation_id"]: envelope})
            self.assertTrue(any("blocked by active dependent" in error for error in errors), errors)

    def test_lifecycle_remote_verified_requires_every_stored_object_verified(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "operations/schemas").mkdir(parents=True)
            (root / "registry/records/2026/12").mkdir(parents=True)
            shutil.copyfile(ROOT / "operations/schemas/lifecycle-evidence.schema.json",
                            root / "operations/schemas/lifecycle-evidence.schema.json")
            record = record_for(root)
            record["status"] = "trash"
            path = root / "registry/records/2026/12" / f"{record['asset_id']}.json"
            path.write_text(json.dumps(record), encoding="utf-8")
            envelope = lifecycle_envelope(record)
            envelope["lifecycle_evidence"]["objects"][0]["result"] = "unknown"
            errors = validate_registry.validate_lifecycle_consistency(root, {"project_id": "talesmith"}, {}, {envelope["operation_id"]: envelope})
            self.assertTrue(any("original object is not verified" in error for error in errors), errors)


    def test_permanent_deletion_approval_must_match_registered_creator(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "operations/schemas").mkdir(parents=True)
            (root / "registry/records/2026/12").mkdir(parents=True)
            shutil.copyfile(ROOT / "operations/schemas/lifecycle-evidence.schema.json",
                            root / "operations/schemas/lifecycle-evidence.schema.json")
            record = record_for(root)
            record["status"] = "trash"
            (root / "registry/records/2026/12" / f"{record['asset_id']}.json").write_text(
                json.dumps(record), encoding="utf-8"
            )
            envelope = lifecycle_envelope(record, transition="trash_to_permanently_deleted")
            evidence = envelope["lifecycle_evidence"]
            evidence["approval"] = {
                "approval_id": "approval-0001", "project_id": "talesmith",
                "asset_id": record["asset_id"], "operation_id": envelope["operation_id"],
                "transition": "trash_to_permanently_deleted",
                "approver_identity": {"issuer": "https://identity.example", "subject": "creator-1"},
                "decision": "approved", "approved_at": "2026-12-29T10:00:00+05:30",
                "scope": "exact_asset_operation", "integrity_reference": "sha256:approval-proof",
            }
            registration = {
                "project_id": "talesmith",
                "creator_identity": {"issuer": "https://identity.example", "subject": "creator-1"},
            }
            errors = validate_registry.validate_lifecycle_consistency(
                root, registration, {}, {envelope["operation_id"]: envelope}
            )
            self.assertEqual(errors, [])

    def test_lifecycle_operation_envelope_requires_lifecycle_evidence(self):
        from jsonschema import Draft202012Validator, ValidationError
        schema = json.loads((ROOT / "operations/schemas/operation-envelope.schema.json").read_text(encoding="utf-8"))
        envelope = lifecycle_envelope(record_for(Path(".")))
        del envelope["lifecycle_evidence"]
        with self.assertRaises(ValidationError):
            Draft202012Validator(schema).validate(envelope)


    def test_bulk_manifest_digest_and_target_set_are_validated(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "operations/schemas").mkdir(parents=True)
            (root / "operations/manifests").mkdir(parents=True)
            shutil.copyfile(ROOT / "operations/schemas/bulk-manifest.schema.json",
                            root / "operations/schemas/bulk-manifest.schema.json")
            manifest = bulk_manifest_for([
                {"asset_id": "ts-th.fu.mo.ni-bg-img-2912.0001", "expected_revision": 2},
                {"asset_id": "ts-th.fu.mo.ni-bg-img-2912.0002", "expected_revision": 5},
            ])
            (root / "operations/manifests/manifest-0001.json").write_text(json.dumps(manifest), encoding="utf-8")
            errors, manifests = validate_registry.validate_bulk_manifests(root)
            self.assertEqual(errors, [])
            self.assertIn("manifest-0001", manifests)
            manifest["target_assets"][0]["expected_revision"] = 99
            (root / "operations/manifests/manifest-0001.json").write_text(json.dumps(manifest), encoding="utf-8")
            errors, _ = validate_registry.validate_bulk_manifests(root)
            self.assertTrue(any("manifest_digest does not match" in error for error in errors), errors)

    def test_bulk_manifest_rejects_duplicate_target_assets(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "operations/schemas").mkdir(parents=True)
            (root / "operations/manifests").mkdir(parents=True)
            shutil.copyfile(ROOT / "operations/schemas/bulk-manifest.schema.json",
                            root / "operations/schemas/bulk-manifest.schema.json")
            targets = [{"asset_id": ASSET_ID, "expected_revision": 1}]
            manifest = bulk_manifest_for(targets + targets)
            (root / "operations/manifests/manifest-0001.json").write_text(json.dumps(manifest), encoding="utf-8")
            errors, _ = validate_registry.validate_bulk_manifests(root)
            self.assertTrue(any("duplicate Asset ID" in error for error in errors), errors)


    def test_lifecycle_operation_is_bound_to_exact_frozen_manifest_entry(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "operations/schemas").mkdir(parents=True)
            (root / "operations/manifests").mkdir(parents=True)
            (root / "registry/records/2026/12").mkdir(parents=True)
            shutil.copyfile(ROOT / "operations/schemas/lifecycle-evidence.schema.json",
                            root / "operations/schemas/lifecycle-evidence.schema.json")
            record = record_for(root)
            record["status"] = "trash"
            (root / "registry/records/2026/12" / f"{record['asset_id']}.json").write_text(
                json.dumps(record), encoding="utf-8"
            )
            manifest = bulk_manifest_for([
                {"asset_id": record["asset_id"], "expected_revision": record["revision"]}
            ])
            (root / "operations/manifests/manifest-0001.json").write_text(
                json.dumps(manifest), encoding="utf-8"
            )
            envelope = lifecycle_envelope(record)
            envelope["lifecycle_evidence"]["bulk_manifest"] = {
                "manifest_id": manifest["manifest_id"],
                "manifest_digest": manifest["manifest_digest"],
                "target_count": manifest["target_count"],
                "target_asset_id": record["asset_id"],
                "target_expected_revision": record["revision"],
                "transition": manifest["transition"],
            }
            errors = validate_registry.validate_lifecycle_consistency(
                root, {"project_id": "talesmith"}, {}, {envelope["operation_id"]: envelope},
                {manifest["manifest_id"]: manifest},
            )
            self.assertEqual(errors, [])
            envelope["lifecycle_evidence"]["bulk_manifest"]["target_expected_revision"] += 1
            errors = validate_registry.validate_lifecycle_consistency(
                root, {"project_id": "talesmith"}, {}, {envelope["operation_id"]: envelope},
                {manifest["manifest_id"]: manifest},
            )
            self.assertTrue(any("bulk manifest binding revision does not match" in error for error in errors), errors)


    def test_trash_dependent_blocks_permanent_deletion(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "operations/schemas").mkdir(parents=True)
            (root / "registry/records/2026/12").mkdir(parents=True)
            shutil.copyfile(ROOT / "operations/schemas/lifecycle-evidence.schema.json",
                            root / "operations/schemas/lifecycle-evidence.schema.json")
            target = record_for(root)
            target["status"] = "trash"
            dependent = record_for(root)
            dependent["asset_id"] = "ts-th.fu.mo.ni-bg-img-2912.0002"
            dependent["stored_filename"] = dependent["asset_id"] + ".png"
            dependent["repository_path"] = f"assets/2026/12/29/{dependent['asset_id']}.png"
            dependent["status"] = "trash"
            dependent["dependencies"] = [{"kind": "blocking", "reference_id": target["asset_id"]}]
            for item in (target, dependent):
                (root / "registry/records/2026/12" / f"{item['asset_id']}.json").write_text(
                    json.dumps(item), encoding="utf-8"
                )
            envelope = lifecycle_envelope(target, transition="trash_to_permanently_deleted")
            envelope["lifecycle_evidence"]["approval"] = {
                "approval_id": "approval-0001", "project_id": "talesmith",
                "asset_id": target["asset_id"], "operation_id": envelope["operation_id"],
                "transition": "trash_to_permanently_deleted",
                "approver_identity": {"issuer": "https://identity.example", "subject": "creator-1"},
                "decision": "approved", "approved_at": "2026-12-29T10:00:00+05:30",
                "scope": "exact_asset_operation", "integrity_reference": "sha256:approval-proof",
            }
            registration = {
                "project_id": "talesmith",
                "creator_identity": {"issuer": "https://identity.example", "subject": "creator-1"},
            }
            errors = validate_registry.validate_lifecycle_consistency(
                root, registration, {}, {envelope["operation_id"]: envelope}
            )
            self.assertTrue(any("trash_to_permanently_deleted blocked by trash dependent" in error for error in errors), errors)


    def test_bulk_result_requires_complete_frozen_target_set_and_aggregate(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "operations/schemas").mkdir(parents=True)
            (root / "operations/bulk-results").mkdir(parents=True)
            shutil.copyfile(ROOT / "operations/schemas/bulk-result.schema.json",
                            root / "operations/schemas/bulk-result.schema.json")
            manifest = bulk_manifest_for([
                {"asset_id": "ts-th.fu.mo.ni-bg-img-2912.0001", "expected_revision": 1},
                {"asset_id": "ts-th.fu.mo.ni-bg-img-2912.0002", "expected_revision": 2},
            ])
            entries = [
                {"asset_id": item["asset_id"], "operation_id": f"op-bulk-000{i+1}",
                 "outcome": "success", "operation_status": "audit_committed"}
                for i, item in enumerate(manifest["target_assets"])
            ]
            result = bulk_result_for(manifest, entries)
            (root / "operations/bulk-results/manifest-0001.json").write_text(json.dumps(result), encoding="utf-8")
            from jsonschema import Draft202012Validator
            schema = json.loads((ROOT / "operations/schemas/bulk-result.schema.json").read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)
            errors = validate_registry.validate_bulk_results(root, {"manifest-0001": manifest}, {})
            # Missing per-asset operation envelopes are intentionally rejected.
            self.assertTrue(any("missing per-asset operation envelope" in error for error in errors), errors)

    def test_bulk_result_aggregate_outcome_must_match_asset_outcomes(self):
        from jsonschema import Draft202012Validator
        schema = json.loads((ROOT / "operations/schemas/bulk-result.schema.json").read_text(encoding="utf-8"))
        manifest = bulk_manifest_for([
            {"asset_id": ASSET_ID, "expected_revision": 1},
            {"asset_id": "ts-th.fu.mo.ni-bg-img-2912.0002", "expected_revision": 1},
        ])
        result = bulk_result_for(manifest, [
            {"asset_id": ASSET_ID, "operation_id": "op-bulk-0001", "outcome": "success", "operation_status": "audit_committed"},
            {"asset_id": "ts-th.fu.mo.ni-bg-img-2912.0002", "operation_id": "op-bulk-0002", "outcome": "failure", "operation_status": "prepared"},
        ], aggregate_outcome="success")
        Draft202012Validator(schema).validate(result)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "operations/schemas").mkdir(parents=True)
            (root / "operations/bulk-results").mkdir(parents=True)
            shutil.copyfile(ROOT / "operations/schemas/bulk-result.schema.json",
                            root / "operations/schemas/bulk-result.schema.json")
            (root / "operations/bulk-results/manifest-0001.json").write_text(json.dumps(result), encoding="utf-8")
            errors = validate_registry.validate_bulk_results(root, {"manifest-0001": manifest}, {})
            self.assertTrue(any("aggregate_outcome does not match" in error for error in errors), errors)


    def test_completed_bulk_result_accepts_exact_successful_operation_set(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "operations/schemas").mkdir(parents=True)
            (root / "operations/bulk-results").mkdir(parents=True)
            shutil.copyfile(ROOT / "operations/schemas/bulk-result.schema.json",
                            root / "operations/schemas/bulk-result.schema.json")
            manifest = bulk_manifest_for([
                {"asset_id": ASSET_ID, "expected_revision": 1},
                {"asset_id": "ts-th.fu.mo.ni-bg-img-2912.0002", "expected_revision": 3},
            ])
            operations = {}
            entries = []
            for index, target in enumerate(manifest["target_assets"], start=1):
                operation_id = f"op-bulk-000{index}"
                operations[operation_id] = {
                    "operation_id": operation_id, "status": "audit_committed",
                    "lifecycle_evidence": {
                        "asset_id": target["asset_id"],
                        "bulk_manifest": {
                            "manifest_id": manifest["manifest_id"],
                            "manifest_digest": manifest["manifest_digest"],
                        },
                    },
                }
                entries.append({
                    "asset_id": target["asset_id"], "operation_id": operation_id,
                    "outcome": "success", "operation_status": "audit_committed",
                })
            result = bulk_result_for(manifest, entries)
            (root / "operations/bulk-results/manifest-0001.json").write_text(
                json.dumps(result), encoding="utf-8"
            )
            errors = validate_registry.validate_bulk_results(
                root, {manifest["manifest_id"]: manifest}, operations
            )
            self.assertEqual(errors, [])


    def test_required_repository_roots_are_enforced_without_registration(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for relative in validate_registry.REQUIRED_PATHS:
                if relative != "operations/bulk-results":
                    (root / relative).mkdir(parents=True, exist_ok=True)
            errors = validate_registry.validate_repository_roots(root)
            self.assertTrue(any("operations/bulk-results" in error for error in errors), errors)

    def test_metadata_symlinks_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            metadata = root / "operations/manifests"
            metadata.mkdir(parents=True)
            outside = Path(temporary).parent / (Path(temporary).name + "-outside.json")
            outside.write_text("{}", encoding="utf-8")
            try:
                (metadata / "linked.json").symlink_to(outside)
                errors = validate_registry.validate_metadata_tree(root)
                self.assertTrue(any("symlink is not permitted" in error for error in errors), errors)
            finally:
                outside.unlink(missing_ok=True)

    def test_unexpected_non_json_metadata_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / "operations/bulk-results"
            folder.mkdir(parents=True)
            (folder / "notes.txt").write_text("not metadata", encoding="utf-8")
            errors = validate_registry.validate_metadata_tree(root)
            self.assertTrue(any("unrecognised non-JSON file" in error for error in errors), errors)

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
