import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from odoo_field_diff.cli import ExportError, load_export


class CliTests(unittest.TestCase):
    def run_cli(self, old_value, new_value):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old_path = root / "old.json"
            new_path = root / "new.json"
            old_path.write_text(json.dumps(old_value), encoding="utf-8")
            new_path.write_text(json.dumps(new_value), encoding="utf-8")
            return subprocess.run(
                [sys.executable, "-m", "odoo_field_diff", str(old_path), str(new_path)],
                text=True,
                capture_output=True,
                check=False,
            )

    def test_success_prints_sorted_groups_and_returns_zero(self):
        result = self.run_cli(
            {
                "removed": {"type": "char"},
                "changed": {"type": "selection"},
                "same": {"type": "many2one"},
            },
            {
                "same": {"type": "many2one"},
                "added": {"type": "boolean"},
                "changed": {"type": "float"},
            },
        )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(
            result.stdout,
            "Added:\n  added\n"
            "Removed:\n  removed\n"
            "Type Changed:\n  changed: selection → float\n",
        )
        self.assertEqual(result.stderr, "")
        self.assertNotIn("same", result.stdout)

    def test_no_differences_prints_empty_groups(self):
        result = self.run_cli({"same": {"type": "char"}}, {"same": {"type": "char"}})

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.count("(none)"), 3)

    def test_malformed_json_returns_error_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old_path = root / "old.json"
            new_path = root / "new.json"
            old_path.write_text("{broken", encoding="utf-8")
            new_path.write_text("{}", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "odoo_field_diff", str(old_path), str(new_path)],
                text=True,
                capture_output=True,
                check=False,
            )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("error: invalid JSON", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_unreadable_file_returns_error_without_traceback(self):
        result = subprocess.run(
            [sys.executable, "-m", "odoo_field_diff", "missing.json", "also-missing.json"],
            text=True,
            capture_output=True,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("error: cannot read missing.json", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_rejects_non_object_export(self):
        result = self.run_cli([], {})

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("top-level JSON value must be an object", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_rejects_invalid_field_definitions(self):
        invalid_definitions = [None, [], {}, {"type": ""}, {"type": 3}]
        for definition in invalid_definitions:
            with self.subTest(definition=definition):
                result = self.run_cli({"bad_field": definition}, {})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("invalid field 'bad_field'", result.stderr)
                self.assertNotIn("Traceback", result.stderr)


class LoadExportTests(unittest.TestCase):
    def test_loads_valid_export_and_ignores_extra_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fields.json"
            value = {"name": {"type": "char", "string": "Name"}}
            path.write_text(json.dumps(value), encoding="utf-8")

            self.assertEqual(load_export(path), value)

    def test_rejects_whitespace_only_type(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fields.json"
            path.write_text('{"name": {"type": "  "}}', encoding="utf-8")

            with self.assertRaises(ExportError):
                load_export(path)


if __name__ == "__main__":
    unittest.main()
