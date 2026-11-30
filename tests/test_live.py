import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import call, patch

from odoo_field_diff.cli import main


class LiveTests(unittest.TestCase):
    args = [
        "live", "hr.employee",
        "--old-url", "http://127.0.0.1:8013", "--old-db", "legacy",
        "--old-user", "developer",
        "--new-url", "https://odoo.example", "--new-db", "migrated",
        "--new-user", "developer",
    ]
    secrets = {"ODOO_OLD_SECRET": "old-test", "ODOO_NEW_SECRET": "new-test"}

    def test_compares_local_and_remote_model_metadata(self):
        stdout, stderr = StringIO(), StringIO()
        with patch.dict("os.environ", self.secrets), redirect_stdout(stdout):
            with patch("odoo_field_diff.live.ServerProxy") as proxy:
                rpc = proxy.return_value.__enter__.return_value
                rpc.authenticate.side_effect = [13, 19]
                rpc.execute_kw.side_effect = [
                    {"name": {"type": "char"}, "legacy": {"type": "text"}},
                    {"name": {"type": "char"}, "modern": {"type": "boolean"}},
                ]

                self.assertEqual(main(self.args, stderr), 0)

                self.assertEqual(
                    rpc.execute_kw.call_args_list,
                    [
                        call("legacy", 13, "old-test", "hr.employee", "fields_get", [],
                             {"attributes": ["type"]}),
                        call("migrated", 19, "new-test", "hr.employee", "fields_get", [],
                             {"attributes": ["type"]}),
                    ],
                )
        self.assertEqual(stderr.getvalue(), "")
        self.assertEqual(
            stdout.getvalue(),
            "Added:\n  modern\nRemoved:\n  legacy\n"
            "Type Changed:\n  (none)\nUnchanged:\n  name\n",
        )

    def test_failed_authentication_stops_before_fetching_fields(self):
        stderr = StringIO()
        with patch.dict("os.environ", self.secrets):
            with patch("odoo_field_diff.live.ServerProxy") as proxy:
                rpc = proxy.return_value.__enter__.return_value
                rpc.authenticate.return_value = False

                self.assertEqual(main(self.args, stderr), 2)
                rpc.execute_kw.assert_not_called()

        self.assertIn("old server: authentication failed", stderr.getvalue())
        self.assertNotIn(self.secrets["ODOO_OLD_SECRET"], stderr.getvalue())
