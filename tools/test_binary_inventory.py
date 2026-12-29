"""Filesystem-level checks for committed binary inventory locations."""
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
