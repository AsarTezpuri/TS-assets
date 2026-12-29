"""Canonical repository path layout checks."""
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
