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

    def test_missing_preview_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "assets").mkdir()
            (root / "previews").mkdir()
            (root / "registry/records/2026/12").mkdir(parents=True)
            primary = b"primary"
            (root / "assets/source.bin").write_bytes(primary)
            record = {
                "status": "active",
                "repository_path": "assets/source.bin",
                "size_bytes": len(primary),
                "sha256": hashlib.sha256(primary).hexdigest(),
                "preview_path": "previews/missing.webp",
                "preview_size_bytes": 3,
                "preview_sha256": hashlib.sha256(b"pre").hexdigest(),
            }
            (root / "registry/records/2026/12/source.json").write_text(json.dumps(record), encoding="utf-8")
            errors, _ = validate_registry.validate_binary_inventory(root)
            self.assertTrue(any("referenced binary missing" in error for error in errors), errors)

    def test_orphan_candidate_is_reported_without_mutation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "assets").mkdir()
            orphan = root / "assets/unreferenced.bin"
            orphan.write_bytes(b"orphan")
            errors, warnings = validate_registry.validate_binary_inventory(root)
            self.assertEqual(errors, [])
            self.assertTrue(any("orphan candidate: assets/unreferenced.bin" in warning for warning in warnings), warnings)
            self.assertEqual(orphan.read_bytes(), b"orphan")

    def test_hard_quota_boundary_is_enforced(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "assets").mkdir()
            (root / "registry/records/2026/12").mkdir(parents=True)
            binary = root / "assets/over.bin"
            binary.write_bytes(b"123")
            record = {
                "status": "active",
                "repository_path": "assets/over.bin",
                "size_bytes": 3,
                "sha256": hashlib.sha256(b"123").hexdigest(),
                "preview_path": None,
            }
            (root / "registry/records/2026/12/over.json").write_text(json.dumps(record), encoding="utf-8")
            with patch.object(validate_registry, "HARD_QUOTA_BYTES", 2):
                errors, _ = validate_registry.validate_binary_inventory(root)
            self.assertTrue(any("exceeds hard quota" in error for error in errors), errors)

    def test_symlinked_binary_root_entry_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repo"
            outside = Path(temporary) / "outside.bin"
            root.mkdir()
            (root / "assets").mkdir()
            outside.write_bytes(b"outside")
            (root / "assets/escape.bin").symlink_to(outside)
            errors, _ = validate_registry.validate_binary_inventory(root)
            self.assertTrue(any("symlink is not permitted" in error for error in errors), errors)

    def test_preview_size_and_hash_mismatch_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "assets").mkdir()
            (root / "previews").mkdir()
            (root / "registry/records/2026/12").mkdir(parents=True)
            primary, preview = b"primary", b"actual-preview"
            (root / "assets/source.bin").write_bytes(primary)
            (root / "previews/source.webp").write_bytes(preview)
            record = {
                "status": "active",
                "repository_path": "assets/source.bin",
                "size_bytes": len(primary),
                "sha256": hashlib.sha256(primary).hexdigest(),
                "preview_path": "previews/source.webp",
                "preview_size_bytes": 1,
                "preview_sha256": "0" * 64,
            }
            (root / "registry/records/2026/12/source.json").write_text(json.dumps(record), encoding="utf-8")
            errors, _ = validate_registry.validate_binary_inventory(root)
            self.assertTrue(any("previews/source.webp size" in error for error in errors), errors)
            self.assertTrue(any("previews/source.webp SHA-256 mismatch" in error for error in errors), errors)

    def test_trash_assets_and_previews_still_count_toward_quota(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "assets").mkdir()
            (root / "previews").mkdir()
            (root / "registry/records/2026/12").mkdir(parents=True)
            primary, preview = b"123", b"456"
            (root / "assets/trash.bin").write_bytes(primary)
            (root / "previews/trash.webp").write_bytes(preview)
            record = {
                "status": "trash",
                "repository_path": "assets/trash.bin",
                "size_bytes": len(primary),
                "sha256": hashlib.sha256(primary).hexdigest(),
                "preview_path": "previews/trash.webp",
                "preview_size_bytes": len(preview),
                "preview_sha256": hashlib.sha256(preview).hexdigest(),
            }
            (root / "registry/records/2026/12/trash.json").write_text(json.dumps(record), encoding="utf-8")
            with patch.object(validate_registry, "HARD_QUOTA_BYTES", 5):
                errors, _ = validate_registry.validate_binary_inventory(root)
            self.assertTrue(any("exceeds hard quota" in error for error in errors), errors)

    def test_permanently_deleted_absent_objects_contribute_zero_quota(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "assets").mkdir()
            (root / "previews").mkdir()
            (root / "registry/records/2026/12").mkdir(parents=True)
            record = {
                "status": "permanently_deleted",
                "repository_path": "assets/removed.bin",
                "size_bytes": 999,
                "sha256": "0" * 64,
                "preview_path": "previews/removed.webp",
                "preview_size_bytes": 999,
                "preview_sha256": "0" * 64,
            }
            (root / "registry/records/2026/12/removed.json").write_text(json.dumps(record), encoding="utf-8")
            errors, _ = validate_registry.validate_binary_inventory(root)
            self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
