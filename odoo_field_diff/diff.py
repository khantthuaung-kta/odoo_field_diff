"""Pure comparison of Odoo field metadata."""

from dataclasses import dataclass
from typing import Mapping


FieldMetadata = Mapping[str, Mapping[str, object]]


@dataclass(frozen=True)
class TypeChange:
    """A field whose Odoo type differs between exports."""

    name: str
    old_type: str
    new_type: str


@dataclass(frozen=True)
class FieldDiff:
    """The relevant differences between two metadata exports."""

    added: tuple[str, ...]
    removed: tuple[str, ...]
    type_changed: tuple[TypeChange, ...]


def compare_fields(old: FieldMetadata, new: FieldMetadata) -> FieldDiff:
    """Compare validated field exports by technical field name."""
    old_names = set(old)
    new_names = set(new)
    shared_names = old_names & new_names

    type_changed = tuple(
        TypeChange(name, str(old[name]["type"]), str(new[name]["type"]))
        for name in sorted(shared_names)
        if old[name]["type"] != new[name]["type"]
    )

    return FieldDiff(
        added=tuple(sorted(new_names - old_names)),
        removed=tuple(sorted(old_names - new_names)),
        type_changed=type_changed,
    )
