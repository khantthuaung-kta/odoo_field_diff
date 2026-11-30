# Odoo Field Diff CLI

Odoo Field Diff compares two local `fields_get()` JSON exports for the same
Odoo model. It reports fields that were added, removed, or changed type.

It supports Python 3.10 and newer and has no runtime dependencies outside the
standard library.

## Usage

Each input must be a JSON object keyed by technical field name. Every field
definition must contain a nonempty string `type`; other metadata is ignored.

```console
$ python -m odoo_field_diff old.json new.json
```

Differences do not produce a failure exit status. A successful comparison
returns 0 even when changes are found. Unreadable files, malformed JSON, and
invalid field definitions produce a clear error on standard error and return a
nonzero status.

## Illustrative Odoo 13 to 19 example

The files in `examples/` are small, illustrative `hr.leave` excerpts derived
from public sources. They are not actual production exports.

```console
$ python -m odoo_field_diff examples/hr_leave_odoo13.json examples/hr_leave_odoo19.json
Added:
  can_cancel
Removed:
  manager_id
Type Changed:
  request_hour_from: selection → float
```

The unchanged `employee_id` field is omitted.

## Scope and limitations

This tool compares field names and their declared Odoo types only. It does not
connect to Odoo or PostgreSQL, compare SQL schemas, inspect record values, or
perform migration writes. It does not provide a web UI or multi-model mode.

Compare exports for the same model using equivalent access. Installed modules
and user permissions can affect the fields returned by Odoo. “Removed” means
only that a field is missing from the new export; it does not establish that
the field was deleted or renamed. In particular, this example does not claim
that `manager_id` was renamed.

## Tests

```console
$ python -m unittest discover -s tests
```
