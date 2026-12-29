"""Tests for the TS-assets registry validation entry point."""
import unittest

from tools import validate_registry


class RegistryValidationTests(unittest.TestCase):
    def test_schema_documents_are_valid(self):
        self.assertEqual(validate_registry.validate_schema_documents(), [])

    def test_records_are_valid(self):
        self.assertEqual(validate_registry.validate_records(), [])

    def test_state_documents_are_valid(self):
        self.assertEqual(validate_registry.validate_state_documents(), [])


if __name__ == "__main__":
    unittest.main()
