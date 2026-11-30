"""Command-line interface for comparing Odoo field exports."""

import argparse
import json
import sys
from pathlib import Path
from typing import TextIO

from .diff import FieldDiff, FieldMetadata, compare_fields


class ExportError(ValueError):
    """A field export could not be read or validated."""


def load_export(path: Path) -> FieldMetadata:
    """Load and validate one ``fields_get()`` JSON export."""
    try:
        with path.open(encoding="utf-8") as stream:
            value = json.load(stream)
    except OSError as error:
        raise ExportError(f"cannot read {path}: {error}") from error
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ExportError(f"invalid JSON in {path}: {error}") from error

    return validate_export(value, str(path))


def validate_export(value: object, source: str) -> FieldMetadata:
    if not isinstance(value, dict):
        raise ExportError(f"invalid export in {source}: top-level JSON value must be an object")

    for name, metadata in value.items():
        if not isinstance(metadata, dict):
            raise ExportError(
                f"invalid field {name!r} in {source}: definition must be an object"
            )
        field_type = metadata.get("type")
        if not isinstance(field_type, str) or not field_type.strip():
            raise ExportError(
                f"invalid field {name!r} in {source}: 'type' must be a nonempty string"
            )

    return value


def format_diff(result: FieldDiff) -> str:
    """Render a field diff in a stable, human-readable format."""
    lines = ["Added:"]
    lines.extend(f"  {name}" for name in result.added)
    if not result.added:
        lines.append("  (none)")

    lines.append("Removed:")
    lines.extend(f"  {name}" for name in result.removed)
    if not result.removed:
        lines.append("  (none)")

    lines.append("Type Changed:")
    lines.extend(
        f"  {change.name}: {change.old_type} → {change.new_type}"
        for change in result.type_changed
    )
    if not result.type_changed:
        lines.append("  (none)")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m odoo_field_diff",
        description="Compare two local Odoo fields_get() JSON exports.",
    )
    parser.add_argument("old", type=Path, help="old JSON export")
    parser.add_argument("new", type=Path, help="new JSON export")
    parser.epilog = "Compare running servers with: python -m odoo_field_diff live --help"
    return parser


def main(argv: list[str] | None = None, stderr: TextIO = sys.stderr) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "live":
        from .live import run_live

        return run_live(argv[1:], stderr)

    args = build_parser().parse_args(argv)
    try:
        old = load_export(args.old)
        new = load_export(args.new)
    except ExportError as error:
        print(f"error: {error}", file=stderr)
        return 2

    print(format_diff(compare_fields(old, new)))
    return 0
