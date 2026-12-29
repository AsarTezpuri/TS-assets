"""Durable asset-ID allocation state schema checks."""
import json
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
