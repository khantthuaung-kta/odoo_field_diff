# Odoo Field Diff CLI

Odoo Field Diff helps developers check field compatibility during an Odoo
migration. Compare the same model across two running instances or two saved
`fields_get()` exports. For example, use Odoo 13 as the baseline and check which
`hr.employee` fields are still visible in the Odoo 19 migration database.

It supports Python 3.10 and newer and has no runtime dependencies outside the
standard library.

## Compare running Odoo servers

Run these commands from the repository root with Python 3.10 or newer. Each
instance needs a reachable Odoo XML-RPC endpoint, its database name, and a login
that can inspect the model. Use accounts with equivalent access on both sides.

Set `ODOO_OLD_SECRET` and `ODOO_NEW_SECRET` to the corresponding passwords or
API keys where supported. In Bash, these commands read the secrets without
echoing them or putting their values in shell history.

```bash
read -rsp 'Old Odoo password or API key: ' ODOO_OLD_SECRET; echo
read -rsp 'New Odoo password or API key: ' ODOO_NEW_SECRET; echo
export ODOO_OLD_SECRET ODOO_NEW_SECRET
```

### Local Odoo 13 and local Odoo 19

Replace the ports, database names, and logins with your own values.

```sh
python3 -m odoo_field_diff live hr.employee \
  --old-url http://127.0.0.1:8013 --old-db odoo13 --old-user developer \
  --new-url http://127.0.0.1:8019 --new-db odoo19 --new-user developer
```

### Remote Odoo 13 and local Odoo 19

```sh
python3 -m odoo_field_diff live hr.employee \
  --old-url https://odoo13.example.com --old-db legacy --old-user developer \
  --new-url http://127.0.0.1:8019 --new-db odoo19 --new-user developer
```

Either side can use a remote HTTPS base URL. HTTP is accepted for loopback
hosts. If a connection fails, check the URL, database name, credentials, and
model permissions on the side named in the error. The server must expose
[Odoo's XML-RPC API](https://www.odoo.com/documentation/19.0/developer/reference/external_rpc_api.html).

### Read the report

- **Added** appears only in the new response.
- **Removed** appears only in the old response. Installed modules and user
  permissions can affect visibility, so investigate missing fields before
  concluding that they were deleted or renamed.
- **Type Changed** appears on both sides with different declared types.
- **Unchanged** appears on both sides with the same declared type.

A successful comparison returns exit status 0 regardless of the differences.

## Compare saved JSON exports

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
connect directly to PostgreSQL, compare SQL schemas, inspect record values, or
perform migration writes. It does not provide a web UI or multi-model mode.

## Tests

```console
$ python -m unittest discover -s tests
```
