import unittest

from odoo_field_diff.diff import FieldDiff, TypeChange, compare_fields


class CompareFieldsTests(unittest.TestCase):
    def test_reports_sorted_added_removed_and_type_changed_fields(self):
        old = {
            "z_removed": {"type": "char"},
            "changed": {"type": "selection"},
            "a_removed": {"type": "integer"},
            "unchanged": {"type": "many2one", "string": "Employee"},
        }
        new = {
            "z_added": {"type": "boolean"},
            "unchanged": {"type": "many2one", "string": "Worker"},
            "changed": {"type": "float"},
            "a_added": {"type": "date"},
        }

        self.assertEqual(
            compare_fields(old, new),
            FieldDiff(
                added=("a_added", "z_added"),
                removed=("a_removed", "z_removed"),
                type_changed=(TypeChange("changed", "selection", "float"),),
            ),
        )

    def test_ignores_unchanged_fields_and_other_metadata(self):
        old = {"employee_id": {"type": "many2one", "required": False}}
        new = {"employee_id": {"type": "many2one", "required": True}}

        self.assertEqual(compare_fields(old, new), FieldDiff((), (), ()))

    def test_empty_exports_have_no_differences(self):
        self.assertEqual(compare_fields({}, {}), FieldDiff((), (), ()))


if __name__ == "__main__":
    unittest.main()
