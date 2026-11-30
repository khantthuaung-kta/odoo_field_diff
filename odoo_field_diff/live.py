"""Read field metadata from running Odoo instances."""

import argparse
import os
from http.client import HTTPException
from typing import TextIO
from urllib.parse import urlsplit
from xml.parsers.expat import ExpatError
from xmlrpc.client import Error, ServerProxy

from .cli import ExportError, format_diff, validate_export
from .diff import FieldMetadata, compare_fields


def fetch_fields(url: str, db: str, user: str, secret: str, model: str) -> object:
    base = url.rstrip("/") + "/xmlrpc/2"
    with ServerProxy(base + "/common") as common:
        uid = common.authenticate(db, user, secret, {})
    if type(uid) is not int or uid <= 0:
        raise ExportError("authentication failed; check database and credentials")
    with ServerProxy(base + "/object") as objects:
        return objects.execute_kw(
            db, uid, secret, model, "fields_get", [], {"attributes": ["type"]}
        )


def load_endpoint(args: argparse.Namespace, side: str) -> FieldMetadata:
    url = getattr(args, f"{side}_url")
    secret_name = f"ODOO_{side.upper()}_SECRET"
    secret = os.environ.get(secret_name)
    if not secret:
        raise ExportError(f"{side} server: set {secret_name}")
    try:
        parsed = urlsplit(url)
        if (
            not parsed.hostname
            or parsed.username is not None
            or parsed.query
            or parsed.fragment
            or not (
                parsed.scheme == "https"
                or (parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"})
            )
        ):
            raise ExportError("use an HTTPS base URL or a loopback HTTP URL, without credentials")
        result = fetch_fields(
            url, getattr(args, f"{side}_db"), getattr(args, f"{side}_user"),
            secret, args.model,
        )
    except ExportError as error:
        raise ExportError(f"{side} server: {error}") from None
    except (Error, HTTPException, OSError, ExpatError, ValueError) as error:
        raise ExportError(
            f"{side} server: Odoo RPC failed ({type(error).__name__}); "
            "check the URL, credentials, model and permissions"
        ) from None
    return validate_export(result, f"{side} server")


def run_live(argv: list[str], stderr: TextIO) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m odoo_field_diff live",
        description="Compare field metadata from two running Odoo instances.",
    )
    parser.add_argument("model", help="technical model name, e.g. hr.employee")
    for side in ("old", "new"):
        for option in ("url", "db", "user"):
            parser.add_argument(f"--{side}-{option}", required=True)
    args = parser.parse_args(argv)
    try:
        old = load_endpoint(args, "old")
        new = load_endpoint(args, "new")
    except ExportError as error:
        print(f"error: {error}", file=stderr)
        return 2

    result = compare_fields(old, new)
    changed_names = {change.name for change in result.type_changed}
    unchanged = sorted((old.keys() & new.keys()) - changed_names)
    print(format_diff(result))
    print("Unchanged:")
    print("\n".join(f"  {name}" for name in unchanged) if unchanged else "  (none)")
    return 0
