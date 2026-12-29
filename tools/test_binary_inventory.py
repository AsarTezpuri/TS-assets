"""Filesystem-level and content-integrity checks for binary inventory."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from tools import validate_registry

ROOT = Path(__file__).resolve().parents[1]


class BinaryInventoryTests(unittest.TestCase):
    def test_asset_and_preview_roots_exist(self):
        self.assertTrue((ROOT / "assets").is_dir())
        self.assertTrue((ROOT / "previews").is_dir())

    def test_inventory_files_are_regular_files(self):
        for folder in (ROOT / "assets", ROOT / "previews"):
            for path in folder.rglob("*"):
                if path.is_symlink():
                    self.fail(f"symlink is not permitted in binary inventory: {path}")
                if path.is_file() and path.name != ".gitkeep":
                    self.assertGreater(path.stat().st_size, 0, str(path))

    def test_no_binary_payload_is_stored_in_registry(self):
        records = ROOT / "registry" / "records"
        for path in records.rglob("*"):
            if path.is_file() and path.name != ".gitkeep":
                self.assertEqual(path.suffix.lower(), ".json", str(path))

    def test_primary_and_preview_bytes_are_verified(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "assets/2026/12/29").mkdir(parents=True)
            (root / "previews/2026/12/29").mkdir(parents=True)
            (root / "registry/records/2026/12").mkdir(parents=True)
            primary, preview = b"primary-binary", b"preview-binary"
            primary_path = "assets/2026/12/29/sample.png"
            preview_path = "previews/2026/12/29/sample.webp"
            (root / primary_path).write_bytes(primary)
            (root / preview_path).write_bytes(preview)
            record = {
                "status": "active",
                "repository_path": primary_path,
                "size_bytes": len(primary),
                "sha256": hashlib.sha256(primary).hexdigest(),
                "preview_path": preview_path,
                "preview_size_bytes": len(preview),
                "preview_sha256": hashlib.sha256(preview).hexdigest(),
            }
            (root / "registry/records/2026/12/sample.json").write_text(
                json.dumps(record), encoding="utf-8"
            )
            errors, warnings = validate_registry.validate_binary_inventory(root)
            self.assertEqual(errors, [])
            self.assertEqual(warnings, [])

    def test_binary_hash_and_size_mismatch_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "assets").mkdir()
            (root / "registry/records/2026/12").mkdir(parents=True)
            binary = root / "assets/sample.bin"
            binary.write_bytes(b"actual")
            record = {
                "status": "active",
                "repository_path": "assets/sample.bin",
                "size_bytes": 99,
                "sha256": "0" * 64,
                "preview_path": None,
            }
            (root / "registry/records/2026/12/sample.json").write_text(
                json.dumps(record), encoding="utf-8"
            )
            errors, _ = validate_registry.validate_binary_inventory(root)
            self.assertTrue(any("size" in error for error in errors), errors)
            self.assertTrue(any("SHA-256 mismatch" in error for error in errors), errors)

    def test_permanently_deleted_object_must_be_absent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "assets").mkdir()
            (root / "registry/records/2026/12").mkdir(parents=True)
            (root / "assets/deleted.bin").write_bytes(b"still here")
            record = {
                "status": "permanently_deleted",
                "repository_path": "assets/deleted.bin",
                "size_bytes": 10,
                "sha256": "0" * 64,
                "preview_path": None,
            }
            (root / "registry/records/2026/12/deleted.json").write_text(
                json.dumps(record), encoding="utf-8"
            )
            errors, _ = validate_registry.validate_binary_inventory(root)
            self.assertTrue(any("permanently deleted object still exists" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
