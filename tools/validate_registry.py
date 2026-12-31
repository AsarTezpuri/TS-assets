#!/usr/bin/env python3
"""Read-only validation of the ResourceMason-TS project repository snapshot.

Runtime storage mutations and remote-provider operations belong to StorageMason-TS.
This validator only inspects committed schemas, metadata, evidence and binaries.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path, PurePosixPath
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parents[1]
HARD_QUOTA_BYTES = 800_000_000
WARNING_THRESHOLDS = (700_000_000, 750_000_000)
ASSET_ID = re.compile(
    r"^(?P<project>[a-z0-9]+)-(?P<scope>sh|[a-z]{2}(?:\.[a-z]{2})*)-"
    r"(?P<purpose>[a-z]{2})-(?P<type>[a-z]{3})-"
    r"(?P<ddmm>(?:0[1-9]|[12][0-9]|3[01])(?:0[1-9]|1[0-2]))\.(?P<serial>[0-9]{4,})$"
)
REQUIRED_PATHS = (
    "assets", "previews", "registry/records", "registry/indexes",
    "registry/state", "audit", "operations/envelopes", "operations/manifests", "operations/bulk-results",
)
METADATA_ROOTS = (
    "registry/records", "registry/indexes", "registry/state", "registry/schemas",
    "audit", "operations/envelopes", "operations/manifests", "operations/bulk-results",
    "operations/schemas",
)


def rel(path: Path, root: Path = ROOT) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def load_json(path: Path, root: Path = ROOT):
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError as exc:
        raise ValueError(f"required JSON file is missing: {rel(path, root)}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f"invalid JSON in {rel(path, root)}: {exc}") from exc


def schema_paths(root: Path = ROOT) -> list[Path]:
    locations = (
        root / "registry" / "schemas",
        root / "registry" / "state",
        root / "audit" / "schemas",
        root / "operations" / "schemas",
    )
    return sorted(path for folder in locations if folder.is_dir()
                  for path in folder.rglob("*.schema.json"))


def validate_repository_roots(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    for relative in REQUIRED_PATHS:
        target = root / relative
        if target.is_symlink() or not target.is_dir():
            errors.append(f"required repository directory is missing or unsafe: {relative}")
    return errors


def validate_metadata_tree(root: Path = ROOT) -> list[str]:
    """Reject symlinks and unrecognised non-JSON files in managed metadata roots."""
    errors: list[str] = []
    for relative in METADATA_ROOTS:
        folder = root / relative
        if not folder.exists() and not folder.is_symlink():
            continue
        if folder.is_symlink() or not folder.is_dir():
            errors.append(f"metadata root is not a safe directory: {relative}")
            continue
        for path in sorted(folder.rglob("*")):
            relative_path = rel(path, root)
            if path.is_symlink():
                errors.append(f"{relative_path}: symlink is not permitted in metadata roots")
                continue
            try:
                path.resolve(strict=False).relative_to(root.resolve())
            except (OSError, ValueError):
                errors.append(f"{relative_path}: metadata path escapes repository root")
                continue
            if path.is_file() and path.name != ".gitkeep" and path.suffix.lower() != ".json":
                errors.append(f"{relative_path}: unrecognised non-JSON file in metadata root")
    return errors


def validate_schema_documents(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    paths = schema_paths(root)
    if not paths:
        return ["no JSON Schema documents found"]
    try:
        from jsonschema.validators import validator_for
    except ImportError:
        return ["jsonschema is required to validate schema documents"]
    for path in paths:
        try:
            if path.is_symlink():
                errors.append(f"{rel(path, root)}: schema symlink is not permitted")
                continue
            schema = load_json(path, root)
            if not isinstance(schema, dict) or not schema.get("$schema"):
                errors.append(f"{rel(path, root)}: missing JSON Schema declaration")
                continue
            if schema.get("type") != "object":
                errors.append(f"{rel(path, root)}: top-level schema type must be object")
            validator_for(schema).check_schema(schema)
        except Exception as exc:
            errors.append(f"{rel(path, root)}: invalid schema: {exc}")
    return errors


def _validator(schema_path: Path, root: Path):
    from jsonschema import Draft202012Validator, validators
    schema = load_json(schema_path, root)
    cls = validators.validator_for(schema)
    cls.check_schema(schema)
    return cls(schema, format_checker=cls.FORMAT_CHECKER)


def _json_files(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    return sorted(p for p in folder.rglob("*.json") if p.is_file() and not p.is_symlink() and not p.name.endswith(".schema.json"))


def validate_records(root: Path = ROOT, timezone_name: str | None = None, project_code: str | None = None) -> list[str]:
    errors: list[str] = []
    schema_path = root / "registry/schemas/asset-record.schema.json"
    if not schema_path.is_file():
        return ["registry/schemas/asset-record.schema.json is missing"]
    try:
        validator = _validator(schema_path, root)
    except Exception as exc:
        return [f"cannot load asset-record schema: {exc}"]

    seen_ids: dict[str, str] = {}
    claimed_paths: dict[str, str] = {}
    records: list[tuple[Path, dict]] = []
    for path in _json_files(root / "registry/records"):
        try:
            record = load_json(path, root)
            validator.validate(record)
            if not isinstance(record, dict):
                errors.append(f"{rel(path, root)}: record must be an object")
                continue
            records.append((path, record))
            asset_id = record["asset_id"]
            if asset_id in seen_ids:
                errors.append(f"{rel(path, root)}: duplicate Asset ID {asset_id} also in {seen_ids[asset_id]}")
            else:
                seen_ids[asset_id] = rel(path, root)

            match = ASSET_ID.fullmatch(asset_id)
            if not match:
                errors.append(f"{rel(path, root)}: Asset ID does not match canonical grammar")
                continue
            if int(match["serial"]) < 1:
                errors.append(f"{rel(path, root)}: Asset ID serial must start at 0001")
            if project_code and match["project"] != project_code:
                errors.append(f"{rel(path, root)}: Asset ID project segment does not match registered project code")
            try:
                date(2000, int(match["ddmm"][2:]), int(match["ddmm"][:2]))
            except ValueError:
                errors.append(f"{rel(path, root)}: Asset ID contains an impossible DDMM date")
            scope = record.get("scope", {})
            if (match["scope"] == "sh") != (scope.get("kind") == "shared"):
                errors.append(f"{rel(path, root)}: shared scope must use sh and story scope must not use sh")
            created, updated = _parse_datetime(record.get("created_at")), _parse_datetime(record.get("updated_at"))
            if created is None or updated is None:
                errors.append(f"{rel(path, root)}: created_at and updated_at must be timezone-aware")
            elif updated < created:
                errors.append(f"{rel(path, root)}: updated_at cannot precede created_at")
            expected = {
                "scope": scope.get("story_code"),
                "purpose_code": record.get("purpose_code"),
                "file_type_code": record.get("file_type_code"),
            }
            for key, value in expected.items():
                id_key = {"scope": "scope", "purpose_code": "purpose", "file_type_code": "type"}[key]
                if value != match[id_key]:
                    errors.append(f"{rel(path, root)}: {key} does not match Asset ID")

            seen_dependencies: set[tuple[str, str]] = set()
            for dependency in record.get("dependencies", []):
                dependency_key = (dependency.get("kind", ""), dependency.get("reference_id", ""))
                if dependency_key in seen_dependencies:
                    errors.append(f"{rel(path, root)}: duplicate dependency reference {dependency_key}")
                seen_dependencies.add(dependency_key)
                if dependency_key[1] == asset_id:
                    errors.append(f"{rel(path, root)}: asset cannot depend on itself")

            uploaded = _parse_datetime(record.get("uploaded_at"))
            local_date = record.get("upload_date_local")
            if uploaded is None:
                errors.append(f"{rel(path, root)}: uploaded_at must be timezone-aware")
            elif timezone_name:
                try:
                    actual_local_date = uploaded.astimezone(ZoneInfo(timezone_name)).date().isoformat()
                    if actual_local_date != local_date:
                        errors.append(f"{rel(path, root)}: upload_date_local does not match uploaded_at in project timezone")
                except ZoneInfoNotFoundError:
                    errors.append(f"project timezone is invalid: {timezone_name}")
            try:
                parsed_date = date.fromisoformat(local_date)
            except (TypeError, ValueError):
                parsed_date = None
                errors.append(f"{rel(path, root)}: upload_date_local must be an ISO date")
            if parsed_date:
                ddmm = parsed_date.strftime("%d%m")
                if ddmm != match["ddmm"]:
                    errors.append(f"{rel(path, root)}: Asset ID DDMM does not match upload_date_local")
                expected_record = f"registry/records/{parsed_date:%Y/%m}/{asset_id}.json"
                if rel(path, root) != expected_record:
                    errors.append(f"{rel(path, root)}: non-canonical record path; expected {expected_record}")
                expected_prefix = f"{parsed_date:%Y/%m/%d}/"
                stored = record.get("stored_filename")
                extension = record.get("extension")
                if stored != asset_id + extension:
                    errors.append(f"{rel(path, root)}: stored_filename must equal Asset ID plus extension")
                expected_asset_path = f"assets/{expected_prefix}{asset_id}{extension}"
                if record.get("repository_path") != expected_asset_path:
                    errors.append(f"{rel(path, root)}: repository_path must be {expected_asset_path}")
                preview_path = record.get("preview_path")
                if preview_path is not None:
                    expected_preview_prefix = f"previews/{expected_prefix}{asset_id}."
                    if not preview_path.startswith(expected_preview_prefix):
                        errors.append(f"{rel(path, root)}: preview_path must use the matching date shard and Asset ID prefix")

            for field in ("repository_path", "preview_path"):
                value = record.get(field)
                if value is None:
                    continue
                if not _safe_relative_path(value):
                    errors.append(f"{rel(path, root)}: unsafe {field}: {value!r}")
                    continue
                owner = claimed_paths.get(value)
                if owner:
                    errors.append(f"{rel(path, root)}: duplicate path claim {value} also used by {owner}")
                else:
                    claimed_paths[value] = rel(path, root)
        except Exception as exc:
            errors.append(f"{rel(path, root)}: {exc}")
    errors.extend(validate_dependency_graph(records))
    return errors


def validate_dependency_graph(records: list[tuple[Path, dict]]) -> list[str]:
    """Validate closed dependency classes, blocking references, and blocking cycles."""
    errors: list[str] = []
    by_id = {
        record.get("asset_id"): (path, record)
        for path, record in records
        if isinstance(record, dict) and isinstance(record.get("asset_id"), str)
    }
    graph: dict[str, list[str]] = {asset_id: [] for asset_id in by_id}

    for asset_id, (path, record) in by_id.items():
        for dependency in record.get("dependencies", []):
            kind = dependency.get("kind")
            reference_id = dependency.get("reference_id")
            if kind not in ("blocking", "informational", "external"):
                errors.append(f"{rel(path)}: unknown dependency kind {kind!r}")
                continue
            if kind == "blocking":
                if reference_id not in by_id:
                    errors.append(
                        f"{rel(path)}: unresolved blocking dependency {reference_id!r} "
                        f"for Asset ID {asset_id}"
                    )
                else:
                    graph[asset_id].append(reference_id)

    # A three-colour DFS reports each directed cycle once and keeps output deterministic.
    state: dict[str, int] = {}
    stack: list[str] = []
    reported: set[tuple[str, ...]] = set()

    def visit(node: str) -> None:
        state[node] = 1
        stack.append(node)
        for target in sorted(graph.get(node, [])):
            target_state = state.get(target, 0)
            if target_state == 0:
                visit(target)
            elif target_state == 1:
                start = stack.index(target)
                cycle = tuple(stack[start:] + [target])
                canonical = min(
                    tuple(cycle[i:-1] + cycle[:i] + (cycle[i],))
                    for i in range(len(cycle) - 1)
                )
                if canonical not in reported:
                    reported.add(canonical)
                    errors.append("blocking dependency cycle detected: " + " -> ".join(cycle))
        stack.pop()
        state[node] = 2

    for asset_id in sorted(graph):
        if state.get(asset_id, 0) == 0:
            visit(asset_id)
    return errors


def _parse_datetime(value):
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None


def _safe_relative_path(value: str) -> bool:
    if not isinstance(value, str) or not value or "\x00" in value or "\\" in value:
        return False
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in ("", ".", "..") for part in value.split("/")):
        return False
    if path.parts and (":" in path.parts[0] or path.parts[0] == ".git"):
        return False
    return True


def _resolve_managed_path(root: Path, value: str) -> Path | None:
    if not _safe_relative_path(value):
        return None
    current = root
    for part in PurePosixPath(value).parts:
        current = current / part
        if current.is_symlink():
            return None
    try:
        current.resolve(strict=False).relative_to(root.resolve())
    except (OSError, ValueError):
        return None
    return current


def validate_state_documents(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    schema_map = {
        "project-registration": root / "registry/state/project-registration.schema.json",
        "asset-id-allocations": root / "registry/state/asset-id-allocations.schema.json",
    }
    for label, schema_path in schema_map.items():
        if not schema_path.is_file():
            errors.append(f"required state schema is missing: {rel(schema_path, root)}")
    if errors:
        return errors
    state_files = _json_files(root / "registry/state")
    for path in state_files:
        name = path.name
        if name in ("project-registration.json", "project.json"):
            schema_path = schema_map["project-registration"]
        elif name in ("asset-id-allocations.json", "allocations.json"):
            schema_path = schema_map["asset-id-allocations"]
        else:
            errors.append(f"{rel(path, root)}: unrecognised state document filename")
            continue
        try:
            _validator(schema_path, root).validate(load_json(path, root))
        except Exception as exc:
            errors.append(f"{rel(path, root)}: {exc}")
    return errors


def validate_registration_invariants(root: Path = ROOT) -> tuple[list[str], dict | None]:
    errors: list[str] = []
    candidates = [root / "registry/state/project-registration.json", root / "registry/state/project.json"]
    path = next((p for p in candidates if p.is_file()), None)
    if path is None:
        return errors, None  # Production registration is intentionally uninitialised.
    try:
        data = load_json(path, root)
    except ValueError as exc:
        return [str(exc)], None
    if not isinstance(data, dict):
        return [f"{rel(path, root)}: project registration must be an object"], None
    expected = {
        "project_id": "talesmith", "project_code": "ts",
        "repository_owner": "TasavvurSmith", "repository_name": "ResourceMason-TS",
        "default_branch": "main",
    }
    for key, value in expected.items():
        if data.get(key) != value:
            errors.append(f"{rel(path, root)}: {key} must be {value!r}")
    quota = data.get("quota_policy", {})
    if quota.get("hard_limit_bytes") != HARD_QUOTA_BYTES:
        errors.append(f"{rel(path, root)}: hard quota must be {HARD_QUOTA_BYTES}")
    if tuple(quota.get("warning_thresholds_bytes", ())) != WARNING_THRESHOLDS:
        errors.append(f"{rel(path, root)}: warning thresholds must be {list(WARNING_THRESHOLDS)}")
    for required in REQUIRED_PATHS:
        if required not in data.get("required_paths", []):
            errors.append(f"{rel(path, root)}: required_paths is missing {required}")
        target = root / required
        if not target.is_dir() or target.is_symlink():
            errors.append(f"{rel(path, root)}: required directory missing or unsafe: {required}")
    try:
        ZoneInfo(data["timezone"])
    except (KeyError, ZoneInfoNotFoundError, TypeError):
        errors.append(f"{rel(path, root)}: timezone must be a valid IANA timezone")
    created, updated = _parse_datetime(data.get("created_at")), _parse_datetime(data.get("updated_at"))
    if created is None or updated is None:
        errors.append(f"{rel(path, root)}: created_at and updated_at must be timezone-aware")
    elif updated < created:
        errors.append(f"{rel(path, root)}: updated_at cannot precede created_at")
    return errors, data


def validate_evidence_documents(root: Path = ROOT) -> tuple[list[str], dict[str, list[dict]], dict[str, dict]]:
    errors: list[str] = []
    schema_specs = (
        (root / "audit/schemas/audit-event.schema.json", root / "audit", "audit"),
        (root / "operations/schemas/operation-envelope.schema.json", root / "operations/envelopes", "operation"),
    )
    lifecycle_schema_path = root / "operations/schemas/lifecycle-evidence.schema.json"
    lifecycle_validator = None
    if lifecycle_schema_path.is_file():
        try:
            lifecycle_validator = _validator(lifecycle_schema_path, root)
        except Exception as exc:
            errors.append(f"cannot load lifecycle evidence schema: {exc}")
    audits: dict[str, list[dict]] = {}
    operations: dict[str, dict] = {}
    seen_event_ids: dict[str, str] = {}
    for schema_path, folder, kind in schema_specs:
        if not schema_path.is_file():
            errors.append(f"required {kind} schema is missing: {rel(schema_path, root)}")
            continue
        for path in _json_files(folder):
            try:
                doc = load_json(path, root)
                _validator(schema_path, root).validate(doc)
                if kind == "audit":
                    occurred = _parse_datetime(doc.get("occurred_at"))
                    if occurred is None:
                        errors.append(f"{rel(path, root)}: occurred_at must be timezone-aware")
                    else:
                        occurred_utc = occurred.astimezone(timezone.utc)
                        expected_dir = folder / occurred_utc.strftime("%Y") / occurred_utc.strftime("%m")
                        if path.parent != expected_dir:
                            errors.append(f"{rel(path, root)}: audit path must be sharded by UTC year/month")
                    expected_audit_path = folder / occurred_utc.strftime("%Y") / occurred_utc.strftime("%m") / f"{doc.get('event_id')}.json" if occurred else None
                    if expected_audit_path is not None and path != expected_audit_path:
                        errors.append(f"{rel(path, root)}: audit filename must match event_id")
                    event_id = doc["event_id"]
                    if event_id in seen_event_ids:
                        errors.append(f"{rel(path, root)}: duplicate event_id {event_id} also in {seen_event_ids[event_id]}")
                    else:
                        seen_event_ids[event_id] = rel(path, root)
                    audits.setdefault(doc["operation_id"], []).append(doc)
                else:
                    expected = folder / f"{doc.get('operation_id')}.json"
                    if path != expected:
                        errors.append(f"{rel(path, root)}: operation envelope filename must match operation_id")
                    if "lifecycle_evidence" in doc:
                        if lifecycle_validator is None:
                            errors.append(f"{rel(path, root)}: lifecycle evidence schema is missing")
                        else:
                            try:
                                lifecycle_validator.validate(doc["lifecycle_evidence"])
                            except Exception as exc:
                                errors.append(f"{rel(path, root)}: invalid lifecycle_evidence: {exc}")
                    key = doc["operation_id"]
                    if key in operations:
                        errors.append(f"{rel(path, root)}: duplicate operation_id {key}")
                    operations[key] = doc
            except Exception as exc:
                errors.append(f"{rel(path, root)}: {exc}")
    return errors, audits, operations



def validate_bulk_manifests(root: Path = ROOT) -> tuple[list[str], dict[str, dict]]:
    """Validate frozen bulk manifests and their deterministic content digests."""
    errors: list[str] = []
    schema_path = root / "operations/schemas/bulk-manifest.schema.json"
    folder = root / "operations/manifests"
    if not schema_path.is_file():
        return [f"required bulk manifest schema is missing: {rel(schema_path, root)}"], {}
    try:
        validator = _validator(schema_path, root)
    except Exception as exc:
        return [f"cannot load bulk manifest schema: {exc}"], {}
    manifests: dict[str, dict] = {}
    for path in _json_files(folder):
        try:
            manifest = load_json(path, root)
            validator.validate(manifest)
            manifest_id = manifest["manifest_id"]
            if path != folder / f"{manifest_id}.json":
                errors.append(f"{rel(path, root)}: bulk manifest filename must match manifest_id")
            if manifest_id in manifests:
                errors.append(f"{rel(path, root)}: duplicate manifest_id {manifest_id}")
            manifests[manifest_id] = manifest
            targets = manifest.get("target_assets", [])
            target_ids = [item.get("asset_id") for item in targets]
            if len(target_ids) != len(set(target_ids)):
                errors.append(f"{rel(path, root)}: duplicate Asset ID in frozen target set")
            if target_ids != sorted(target_ids):
                errors.append(f"{rel(path, root)}: target_assets must be sorted by Asset ID")
            if manifest.get("target_count") != len(targets):
                errors.append(f"{rel(path, root)}: target_count does not match frozen target_assets")
            dependencies = manifest.get("dependency_snapshot", [])
            dependency_keys = [
                (item.get("dependent_asset_id"), item.get("reference_id"), item.get("kind"))
                for item in dependencies
            ]
            if dependency_keys != sorted(dependency_keys):
                errors.append(f"{rel(path, root)}: dependency_snapshot must use canonical sorted order")
            if len(dependency_keys) != len(set(dependency_keys)):
                errors.append(f"{rel(path, root)}: duplicate dependency edge in frozen snapshot")
            payload = {key: value for key, value in manifest.items() if key != "manifest_digest"}
            canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            actual_digest = hashlib.sha256(canonical).hexdigest()
            if manifest.get("manifest_digest") != actual_digest:
                errors.append(f"{rel(path, root)}: manifest_digest does not match canonical manifest payload")
            if _parse_datetime(manifest.get("created_at")) is None:
                errors.append(f"{rel(path, root)}: created_at must be timezone-aware")
        except Exception as exc:
            errors.append(f"{rel(path, root)}: {exc}")
    return errors, manifests


def validate_lifecycle_consistency(
    root: Path = ROOT, registration: dict | None = None,
    audits: dict[str, list[dict]] | None = None, operations: dict[str, dict] | None = None,
    manifests: dict[str, dict] | None = None,
) -> list[str]:
    """Cross-check lifecycle operation evidence against authoritative registry state."""
    errors: list[str] = []
    audits, operations, manifests = audits or {}, operations or {}, manifests or {}
    records: dict[str, dict] = {}
    for path in _json_files(root / "registry/records"):
        try:
            record = load_json(path, root)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        if isinstance(record, dict) and isinstance(record.get("asset_id"), str):
            records[record["asset_id"]] = record

    for operation_id, envelope in operations.items():
        evidence = envelope.get("lifecycle_evidence")
        if evidence is None:
            continue
        if not isinstance(evidence, dict):
            errors.append(f"lifecycle operation {operation_id}: lifecycle_evidence must be an object")
            continue
        asset_id = evidence.get("asset_id")
        prefix = f"lifecycle operation {operation_id}"
        if evidence.get("operation_id") != operation_id:
            errors.append(f"{prefix}: lifecycle evidence operation_id does not match envelope")
        if evidence.get("project_id") != envelope.get("project_id"):
            errors.append(f"{prefix}: lifecycle evidence project_id does not match envelope")
        if registration and evidence.get("project_id") != registration.get("project_id"):
            errors.append(f"{prefix}: lifecycle evidence project_id conflicts with registration")
        record = records.get(asset_id)
        if record is None:
            errors.append(f"{prefix}: target Asset ID {asset_id!r} has no registry record")
            continue
        if record.get("project_id") != evidence.get("project_id"):
            errors.append(f"{prefix}: lifecycle evidence project_id conflicts with target record")

        transition_map = {
            "active_to_trash": ("active", "trash"),
            "trash_to_active": ("trash", "active"),
            "trash_to_permanently_deleted": ("trash", "permanently_deleted"),
        }
        transition = evidence.get("transition")
        expected_pair = transition_map.get(transition)
        actual_pair = (evidence.get("from_status"), evidence.get("to_status"))
        if expected_pair and actual_pair != expected_pair:
            errors.append(f"{prefix}: transition status pair does not match approved transition")
        if transition == "active_to_permanently_deleted":
            errors.append(f"{prefix}: direct Active to Permanently Deleted transition is prohibited")

        expected_revision = evidence.get("expected_asset_revision")
        committed = envelope.get("status") in ("registry_committed", "audit_committed")
        expected_status = evidence.get("to_status") if committed else evidence.get("from_status")
        expected_record_revision = expected_revision + 1 if committed and isinstance(expected_revision, int) else expected_revision
        if record.get("status") != expected_status:
            errors.append(f"{prefix}: registry status does not match operation checkpoint")
        if record.get("revision") != expected_record_revision:
            errors.append(f"{prefix}: registry revision does not match expected lifecycle revision")
        if committed and record.get("operation_id") != operation_id:
            errors.append(f"{prefix}: committed registry record operation_id does not match envelope")

        bulk_binding = evidence.get("bulk_manifest")
        if bulk_binding is not None:
            manifest_id = bulk_binding.get("manifest_id")
            manifest = manifests.get(manifest_id)
            if manifest is None:
                errors.append(f"{prefix}: referenced frozen bulk manifest {manifest_id!r} is missing")
            else:
                if bulk_binding.get("transition") != manifest.get("transition"):
                    errors.append(f"{prefix}: bulk manifest binding transition does not match frozen manifest")
                if bulk_binding.get("manifest_digest") != manifest.get("manifest_digest"):
                    errors.append(f"{prefix}: bulk manifest digest does not match frozen manifest")
                if bulk_binding.get("target_count") != manifest.get("target_count"):
                    errors.append(f"{prefix}: bulk manifest target_count does not match frozen manifest")
                if manifest.get("project_id") != evidence.get("project_id"):
                    errors.append(f"{prefix}: bulk manifest project_id does not match lifecycle operation")
                if manifest.get("transition") != transition:
                    errors.append(f"{prefix}: bulk manifest transition does not match lifecycle operation")
                targets = {
                    item.get("asset_id"): item.get("expected_revision")
                    for item in manifest.get("target_assets", [])
                }
                if asset_id not in targets:
                    errors.append(f"{prefix}: Asset ID is not included in frozen bulk manifest")
                elif targets[asset_id] != expected_revision:
                    errors.append(f"{prefix}: expected asset revision does not match frozen bulk manifest")
                if bulk_binding.get("target_asset_id") != asset_id:
                    errors.append(f"{prefix}: bulk manifest binding target Asset ID does not match operation")
                if bulk_binding.get("target_expected_revision") != expected_revision:
                    errors.append(f"{prefix}: bulk manifest binding revision does not match operation")

        approval = evidence.get("approval")
        if transition == "trash_to_permanently_deleted":
            if not isinstance(approval, dict):
                errors.append(f"{prefix}: permanent deletion requires creator approval evidence")
            else:
                for key, expected in (
                    ("project_id", evidence.get("project_id")),
                    ("asset_id", asset_id),
                    ("operation_id", operation_id),
                    ("transition", transition),
                ):
                    if approval.get(key) != expected:
                        errors.append(f"{prefix}: creator approval {key} does not match lifecycle operation")
                if approval.get("decision") != "approved":
                    if envelope.get("status") != "prepared":
                        errors.append(f"{prefix}: rejected/unapproved deletion cannot advance beyond prepared")
                else:
                    creator = registration.get("creator_identity") if registration else None
                    if not isinstance(creator, dict):
                        errors.append(f"{prefix}: project registration lacks trusted creator_identity")
                    elif approval.get("approver_identity") != creator:
                        errors.append(f"{prefix}: permanent deletion approver is not the registered creator")
        elif approval is not None:
            errors.append(f"{prefix}: creator approval is not permitted for this transition")

        objects = evidence.get("objects", [])
        by_role: dict[str, dict] = {}
        for item in objects:
            role = item.get("role")
            if role in by_role:
                errors.append(f"{prefix}: duplicate {role} object evidence")
            by_role[role] = item
        if set(by_role) != {"original", "preview"}:
            errors.append(f"{prefix}: exactly one original and one preview evidence entry are required")

        preview_expected_absent = record.get("preview_path") is None
        preview = by_role.get("preview")
        if preview:
            if preview_expected_absent and preview.get("result") != "intentionally_absent":
                errors.append(f"{prefix}: absent preview must be explicitly recorded as intentionally_absent")
            if not preview_expected_absent and preview.get("result") == "intentionally_absent":
                errors.append(f"{prefix}: stored preview cannot be recorded as intentionally_absent")

        expected_result = "absent_verified" if transition == "trash_to_permanently_deleted" else "present_verified"
        if envelope.get("status") in ("remote_verified", "registry_committed", "audit_committed"):
            for role, item in by_role.items():
                required_result = "intentionally_absent" if role == "preview" and preview_expected_absent else expected_result
                if item.get("result") != required_result:
                    errors.append(f"{prefix}: {role} object is not verified for the requested transition")
        for role, item in by_role.items():
            result = item.get("result")
            if result == "intentionally_absent":
                if role != "preview" or any(item.get(k) is not None for k in ("provider_id", "object_path", "source_path", "destination_path", "byte_length", "sha256")):
                    errors.append(f"{prefix}: intentionally absent preview must not claim a remote object")
                if item.get("verification_method") != "not_applicable":
                    errors.append(f"{prefix}: intentionally absent preview must use not_applicable verification")
                continue
            if result in ("present_verified", "absent_verified"):
                for key in ("provider_id", "object_path", "verification_method", "provider_response_reference"):
                    if not item.get(key):
                        errors.append(f"{prefix}: {role} {result} evidence is missing {key}")
            if result == "present_verified":
                if not isinstance(item.get("byte_length"), int) or not item.get("sha256"):
                    errors.append(f"{prefix}: verified present {role} must include byte_length and sha256")
            if transition in ("active_to_trash", "trash_to_active"):
                if not item.get("source_path") or not item.get("destination_path"):
                    errors.append(f"{prefix}: {role} move/restore evidence requires source_path and destination_path")
            elif transition == "trash_to_permanently_deleted":
                if not item.get("source_path") or item.get("destination_path") is not None:
                    errors.append(f"{prefix}: {role} deletion evidence requires source_path and null destination_path")

        if transition in transition_map:
            for dependent_id, dependent in records.items():
                if dependent_id == asset_id or dependent.get("status") not in ("active", "trash"):
                    continue
                if any(dep.get("kind") == "blocking" and dep.get("reference_id") == asset_id
                       for dep in dependent.get("dependencies", [])):
                    errors.append(
                        f"{prefix}: {transition} blocked by {dependent.get('status')} dependent Asset ID {dependent_id}"
                    )

        if envelope.get("status") == "audit_committed" and not audits.get(operation_id):
            errors.append(f"{prefix}: audit_committed operation has no audit event")
    return errors


def validate_bulk_results(
    root: Path = ROOT, manifests: dict[str, dict] | None = None,
    operations: dict[str, dict] | None = None,
) -> list[str]:
    """Reconcile aggregate bulk outcomes with every frozen target and its operation."""
    errors: list[str] = []
    manifests, operations = manifests or {}, operations or {}
    schema_path = root / "operations/schemas/bulk-result.schema.json"
    folder = root / "operations/bulk-results"
    if not schema_path.is_file():
        return [f"required bulk result schema is missing: {rel(schema_path, root)}"]
    try:
        validator = _validator(schema_path, root)
    except Exception as exc:
        return [f"cannot load bulk result schema: {exc}"]
    for path in _json_files(folder):
        try:
            result = load_json(path, root)
            validator.validate(result)
            manifest_id = result["manifest_id"]
            if path != folder / f"{manifest_id}.json":
                errors.append(f"{rel(path, root)}: bulk result filename must match manifest_id")
            manifest = manifests.get(manifest_id)
            if manifest is None:
                errors.append(f"{rel(path, root)}: bulk result references missing manifest {manifest_id}")
                continue
            for key in ("manifest_digest", "project_id", "target_count"):
                if result.get(key) != manifest.get(key):
                    errors.append(f"{rel(path, root)}: bulk result {key} does not match frozen manifest")
            created, updated = _parse_datetime(result.get("created_at")), _parse_datetime(result.get("updated_at"))
            if created is None or updated is None:
                errors.append(f"{rel(path, root)}: created_at and updated_at must be timezone-aware")
            elif updated < created:
                errors.append(f"{rel(path, root)}: updated_at cannot precede created_at")
            targets = {
                item.get("asset_id"): item.get("expected_revision")
                for item in manifest.get("target_assets", [])
            }
            entries = result.get("asset_results", [])
            asset_ids = [item.get("asset_id") for item in entries]
            operation_ids = [item.get("operation_id") for item in entries]
            if len(asset_ids) != len(set(asset_ids)):
                errors.append(f"{rel(path, root)}: duplicate Asset ID in bulk result")
            if len(operation_ids) != len(set(operation_ids)):
                errors.append(f"{rel(path, root)}: one operation ID cannot serve multiple bulk targets")
            if set(asset_ids) != set(targets):
                errors.append(f"{rel(path, root)}: bulk result must contain exactly the frozen manifest target set")
            if result.get("target_count") != len(entries):
                errors.append(f"{rel(path, root)}: target_count does not match asset_results")
            for item in entries:
                operation_id = item.get("operation_id")
                envelope = operations.get(operation_id)
                if envelope is None:
                    errors.append(f"{rel(path, root)}: missing per-asset operation envelope {operation_id}")
                    continue
                evidence = envelope.get("lifecycle_evidence") or {}
                binding = evidence.get("bulk_manifest") or {}
                if evidence.get("asset_id") != item.get("asset_id"):
                    errors.append(f"{rel(path, root)}: operation {operation_id} targets a different Asset ID")
                if binding.get("manifest_id") != manifest_id or binding.get("manifest_digest") != manifest.get("manifest_digest"):
                    errors.append(f"{rel(path, root)}: operation {operation_id} is not bound to this frozen manifest")
                if item.get("operation_status") != envelope.get("status"):
                    errors.append(f"{rel(path, root)}: operation status does not match bulk result entry")
                outcome = item.get("outcome")
                op_status = envelope.get("status")
                if outcome == "success" and op_status != "audit_committed":
                    errors.append(f"{rel(path, root)}: successful asset outcome requires audit_committed operation")
                if outcome == "partial" and op_status != "reconciliation_required":
                    errors.append(f"{rel(path, root)}: partial asset outcome requires reconciliation_required operation")
                if outcome == "pending" and op_status in ("audit_committed", "reconciliation_required"):
                    errors.append(f"{rel(path, root)}: terminal operation cannot have pending asset outcome")
                if outcome == "failure" and op_status not in ("prepared",):
                    errors.append(f"{rel(path, root)}: failed asset outcome must remain before remote execution")
            outcomes = [item.get("outcome") for item in entries]
            if result.get("execution_state") == "running":
                if result.get("aggregate_outcome") is not None:
                    errors.append(f"{rel(path, root)}: running bulk result cannot have a final aggregate outcome")
            else:
                if "pending" in outcomes:
                    errors.append(f"{rel(path, root)}: completed bulk result cannot contain pending asset outcomes")
                if outcomes and all(value == "success" for value in outcomes):
                    expected_aggregate = "success"
                elif outcomes and all(value == "failure" for value in outcomes):
                    expected_aggregate = "failure"
                else:
                    expected_aggregate = "partial"
                if result.get("aggregate_outcome") != expected_aggregate:
                    errors.append(f"{rel(path, root)}: aggregate_outcome does not match per-asset outcomes")
        except Exception as exc:
            errors.append(f"{rel(path, root)}: {exc}")
    return errors


def validate_binary_inventory(root: Path = ROOT) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    records_dir = root / "registry/records"
    referenced: set[str] = set()
    used_bytes = 0
    for record_path in _json_files(records_dir):
        try:
            record = load_json(record_path, root)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        if not isinstance(record, dict):
            continue
        status = record.get("status")
        for field, size_field, hash_field in (
            ("repository_path", "size_bytes", "sha256"),
            ("preview_path", "preview_size_bytes", "preview_sha256"),
        ):
            value = record.get(field)
            if value is None:
                continue
            referenced.add(value)
            target = _resolve_managed_path(root, value)
            if target is None:
                errors.append(f"{rel(record_path, root)}: unsafe or symlinked {field}: {value}")
                continue
            if status == "permanently_deleted":
                if target.exists():
                    errors.append(f"{rel(record_path, root)}: permanently deleted object still exists: {value}")
                continue
            if status not in ("active", "trash"):
                continue
            if not target.is_file():
                errors.append(f"{rel(record_path, root)}: referenced binary missing or not a regular file: {value}")
                continue
            actual_size = target.stat().st_size
            expected_size = record.get(size_field)
            if actual_size != expected_size:
                errors.append(f"{rel(record_path, root)}: {value} size {actual_size} != recorded {expected_size}")
            if hash_field:
                digest = hashlib.sha256()
                with target.open("rb") as handle:
                    for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                        digest.update(chunk)
                if digest.hexdigest().lower() != str(record.get(hash_field, "")).lower():
                    errors.append(f"{rel(record_path, root)}: {value} SHA-256 mismatch")
            used_bytes += actual_size
    if used_bytes > HARD_QUOTA_BYTES:
        errors.append(f"logical binary usage {used_bytes} exceeds hard quota {HARD_QUOTA_BYTES}")
    for folder in (root / "assets", root / "previews"):
        if folder.exists():
            for path in sorted(folder.rglob("*")):
                if path.is_symlink():
                    errors.append(f"{rel(path, root)}: symlink is not permitted in managed binary roots")
                elif path.is_file() and path.name != ".gitkeep":
                    relative = rel(path, root)
                    if relative not in referenced:
                        warnings.append(f"orphan candidate: {relative}")
    return errors, warnings


def validate_cross_document_consistency(
    records_root: Path = ROOT, registration: dict | None = None,
    audits: dict[str, list[dict]] | None = None, operations: dict[str, dict] | None = None,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    audits, operations = audits or {}, operations or {}
    record_operation_ids: set[str] = set()
    for path in _json_files(records_root / "registry/records"):
        try:
            record = load_json(path, records_root)
        except ValueError:
            continue
        if not isinstance(record, dict):
            continue
        operation_id = record.get("operation_id")
        if operation_id:
            record_operation_ids.add(operation_id)
        envelope = operations.get(operation_id)
        event_list = audits.get(operation_id, [])
        if envelope and envelope.get("project_id") != record.get("project_id"):
            errors.append(f"{rel(path, records_root)}: operation project_id conflicts with asset record")
        if not envelope:
            warnings.append(f"operation evidence gap for {operation_id}: no envelope found for {rel(path, records_root)}")
        if not event_list:
            warnings.append(f"audit gap for {operation_id}: no audit event found for {rel(path, records_root)}")
        seen_checkpoints: set[tuple[str, str]] = set()
        for event in event_list:
            if event.get("project_id") != record.get("project_id"):
                errors.append(f"{rel(path, records_root)}: audit project_id conflicts with asset record")
            checkpoint = (event.get("event_type", ""), event.get("outcome", ""))
            if checkpoint in seen_checkpoints:
                errors.append(f"{rel(path, records_root)}: repeated indistinguishable audit checkpoint for operation {operation_id}")
            seen_checkpoints.add(checkpoint)
    for operation_id, event_list in audits.items():
        if operation_id not in record_operation_ids:
            for event in event_list:
                warnings.append(
                    f"orphaned audit evidence {event.get('event_id')} for operation {operation_id}: "
                    "no matching registry record; investigate without recreating the record"
                )
    if registration:
        for path in _json_files(records_root / "registry/records"):
            try:
                record = load_json(path, records_root)
            except ValueError:
                continue
            if not isinstance(record, dict):
                continue
            if record.get("project_id") != registration.get("project_id"):
                errors.append(f"{rel(path, records_root)}: project_id conflicts with project registration")
            if record.get("purpose_code") not in registration.get("allowed_purpose_codes", []):
                errors.append(f"{rel(path, records_root)}: purpose_code is not in project catalogue")
            if record.get("file_type_code") not in registration.get("allowed_file_type_codes", []):
                errors.append(f"{rel(path, records_root)}: file_type_code is not in project catalogue")
    return errors, warnings


def validate_allocation_reconciliation(root: Path = ROOT, registration: dict | None = None) -> list[str]:
    errors: list[str] = []
    allocation_path = root / "registry/state/asset-id-allocations.json"
    records = []
    for path in _json_files(root / "registry/records"):
        try:
            records.append((path, load_json(path, root)))
        except ValueError:
            continue
    if not allocation_path.is_file():
        if records:
            errors.append("asset records exist but registry/state/asset-id-allocations.json is missing")
        return errors
    try:
        state = load_json(allocation_path, root)
    except ValueError as exc:
        return [str(exc)]
    if not isinstance(state, dict):
        return [f"{rel(allocation_path, root)}: allocation state must be an object"]
    if registration is None:
        errors.append("allocation state exists without project registration")
    elif state.get("project_id") != registration.get("project_id"):
        errors.append("allocation state project_id conflicts with project registration")
    allocations = {}
    for item in state.get("allocations", []):
        scope = item.get("scope", {})
        key = (
            scope.get("kind"), scope.get("story_code"), item.get("purpose_code"),
            item.get("file_type_code"), item.get("upload_date_local"),
        )
        if key in allocations:
            errors.append(f"duplicate allocation scope: {key}")
        else:
            allocations[key] = item
        for field in ("last_issued_at", "created_at", "updated_at"):
            if _parse_datetime(item.get(field)) is None:
                errors.append(f"allocation {key}: {field} must be timezone-aware")
        created, updated = _parse_datetime(item.get("created_at")), _parse_datetime(item.get("updated_at"))
        if created and updated and updated < created:
            errors.append(f"allocation {key}: updated_at cannot precede created_at")
    highest_by_key = {}
    for path, record in records:
        if not isinstance(record, dict):
            continue
        match = ASSET_ID.fullmatch(str(record.get("asset_id", "")))
        if not match:
            continue
        scope = record.get("scope", {})
        key = (
            scope.get("kind"), scope.get("story_code"), record.get("purpose_code"),
            record.get("file_type_code"), record.get("upload_date_local"),
        )
        serial = int(match["serial"])
        highest_by_key[key] = max(highest_by_key.get(key, 0), serial)
        allocation = allocations.get(key)
        if allocation is None:
            errors.append(f"{rel(path, root)}: no durable allocation entry for {key}")
        elif allocation.get("last_issued_serial", 0) < serial:
            errors.append(f"{rel(path, root)}: allocation high-water mark is below issued serial {serial}")
    for key, highest in highest_by_key.items():
        allocation = allocations.get(key)
        if allocation and allocation.get("last_issued_serial", 0) < highest:
            errors.append(f"allocation high-water mark is below highest issued serial for {key}")
    return errors


def main() -> int:
    errors = validate_repository_roots()
    errors += validate_metadata_tree()
    errors += validate_schema_documents()
    errors += validate_state_documents()
    registration_errors, registration = validate_registration_invariants()
    errors += registration_errors
    record_files = _json_files(ROOT / "registry/records")
    if record_files and registration is None:
        errors.append("asset records exist but project registration is uninitialised")
    errors += validate_records(ROOT, registration.get("timezone") if registration else None, registration.get("project_code") if registration else None)
    errors += validate_allocation_reconciliation(ROOT, registration)
    evidence_errors, audits, operations = validate_evidence_documents()
    errors += evidence_errors
    consistency_errors, consistency_warnings = validate_cross_document_consistency(ROOT, registration, audits, operations)
    errors += consistency_errors
    manifest_errors, manifests = validate_bulk_manifests()
    errors += manifest_errors
    errors += validate_lifecycle_consistency(ROOT, registration, audits, operations, manifests)
    errors += validate_bulk_results(ROOT, manifests, operations)
    binary_errors, warnings = validate_binary_inventory()
    warnings += consistency_warnings
    errors += binary_errors
    if warnings:
        print("ResourceMason-TS validation warnings (review/reconciliation required where applicable):")
        for warning in warnings:
            print(f" - {warning}")
    if errors:
        print("ResourceMason-TS validation failed:")
        for error in errors:
            print(f" - {error}")
        return 1
    print("ResourceMason-TS schemas, records, state, evidence, paths and binary inventory are valid.")
    if registration is None:
        print("Project registration is intentionally uninitialised; no production state was created.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
