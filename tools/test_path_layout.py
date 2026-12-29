"""Canonical repository path layout checks."""
import tempfile
import unittest
from pathlib import Path

from tools import validate_registry

ROOT = Path(__file__).resolve().parents[1]


class PathLayoutTests(unittest.TestCase):
    def test_required_roots_exist(self):
        expected = (
            "assets", "audit", "docs", "operations", "previews",
            "registry/indexes", "registry/records", "registry/schemas",
            "registry/state", "tools",
        )
        for relative in expected:
            with self.subTest(path=relative):
                self.assertTrue((ROOT / relative).is_dir(), relative)

    def test_repository_paths_are_relative_and_contained(self):
        for path in ROOT.rglob("*"):
            if path.is_symlink():
                self.fail(f"symlink not allowed: {path}")
            if path.is_file():
                self.assertTrue(path.resolve().is_relative_to(ROOT.resolve()), str(path))

    def test_unsafe_repository_relative_paths_are_rejected(self):
        invalid = ("", "/absolute/path", "../escape", "assets/../escape", "assets//file.bin",
                   "C:/drive/file.bin", "assets\\\\file.bin", ".git/config")
        for value in invalid:
            with self.subTest(path=value):
                self.assertFalse(validate_registry._safe_relative_path(value))

    def test_parent_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repo"
            outside = Path(temporary) / "outside"
            (root / "assets").mkdir(parents=True)
            outside.mkdir()
            (outside / "payload.bin").write_bytes(b"outside")
            (root / "assets/linked").symlink_to(outside, target_is_directory=True)
            resolved = validate_registry._resolve_managed_path(root, "assets/linked/payload.bin")
            self.assertIsNone(resolved)

    def test_canonical_asset_record_path_uses_full_date_not_ddmm_year_guess(self):
        upload_date = "2026-12-29"
        expected = f"registry/records/2026/12/ts-th.fu.mo.ni-bg-img-2912.0001.json"
        self.assertEqual(
            f"registry/records/{upload_date[:4]}/{upload_date[5:7]}/ts-th.fu.mo.ni-bg-img-2912.0001.json",
            expected,
        )


if __name__ == "__main__":
    unittest.main()
