#!/usr/bin/env python3
"""Validate the committed TS-assets registry and audit documents.

This repository stores project-owned metadata. Runtime storage operations live in
pawn-storage; this script checks the integrity of the metadata snapshot only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_json(path: Path):
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError as exc:
        raise ValueError(f"required JSON file is missing: {path.relative_to(ROOT)}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path.relative_to(ROOT)}: {exc}") from exc


def validate_schema_documents() -> list[str]:
    errors: list[str] = []
    schema_dir = ROOT / "registry" / "schemas"
    schema_files = sorted(schema_dir.glob("*.schema.json"))
    if not schema_files:
        errors.append("no registry schemas found")
    for path in schema_files:
        try:
            schema = load_json(path)
            if not isinstance(schema, dict) or schema.get("$schema") is None:
                errors.append(f"{path.relative_to(ROOT)}: missing JSON Schema declaration")
                continue
            if schema.get("type") != "object":
                errors.append(f"{path.relative_to(ROOT)}: top-level schema type must be object")
            try:
                from jsonschema.validators import validator_for
                validator_for(schema).check_schema(schema)
            except ImportError:
                pass
            except Exception as exc:
                errors.append(f"{path.relative_to(ROOT)}: invalid schema: {exc}")
        except ValueError as exc:
            errors.append(str(exc))
    return errors


def validate_records() -> list[str]:
    errors: list[str] = []
    schema_path = ROOT / "registry" / "schemas" / "asset-record.schema.json"
    if not schema_path.exists():
        return ["registry/schemas/asset-record.schema.json is missing"]
    schema = load_json(schema_path)
    records_dir = ROOT / "registry" / "records"
    for path in sorted(records_dir.glob("*.json")):
        try:
            record = load_json(path)
            from jsonschema import Draft202012Validator
            Draft202012Validator(schema, format_checker=Draft202012Validator.FORMAT_CHECKER).validate(record)
        except ImportError:
            errors.append("jsonschema is required to validate asset records")
            break
        except Exception as exc:
            errors.append(f"{path.relative_to(ROOT)}: {exc}")
    return errors


def validate_state_documents() -> list[str]:
    errors: list[str] = []
    for relative in (
        "registry/state/asset-id-allocations.schema.json",
        "registry/state/project-registration.schema.json",
    ):
        path = ROOT / relative
        if path.exists():
            try:
                load_json(path)
            except ValueError as exc:
                errors.append(str(exc))
        else:
            errors.append(f"required state schema is missing: {relative}")
    return errors


def main() -> int:
    errors = validate_schema_documents() + validate_records() + validate_state_documents()
    if errors:
        print("TS-assets validation failed:")
        for error in errors:
            print(f" - {error}")
        return 1
    print("TS-assets registry schemas, records, and state documents are valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
