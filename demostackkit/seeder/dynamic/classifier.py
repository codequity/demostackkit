"""Extensible structural DocType classification."""

from __future__ import annotations

from collections.abc import Callable
from enum import Enum

from demostackkit.seeder.dynamic.metadata import DocTypeInfo


class DocTypeCategory(str, Enum):
    CHILD_TABLE = "child_table"
    SINGLE = "single"
    VIRTUAL = "virtual"
    SYSTEM = "system"
    TRANSACTION = "transaction"
    MASTER = "master"
    REFERENCE = "reference"
    CONFIGURATION = "configuration"
    UNKNOWN = "unknown"


_SYSTEM_NAMES = {
    "Activity Log",
    "Comment",
    "Communication",
    "Error Log",
    "Version",
    "View Log",
    "Scheduled Job Log",
    "Webhook Request Log",
}
_REFERENCE_NAMES = {
    "Country",
    "Currency",
    "Language",
    "UOM",
    "UOM Category",
    "Industry Type",
    "Salutation",
    "Lead Source",
}


class DocTypeClassifier:
    """Structural signals first; business heuristics are overridable."""

    def __init__(self) -> None:
        self._rules: list[tuple[Callable[[DocTypeInfo], bool], DocTypeCategory]] = []

    def register(self, predicate: Callable[[DocTypeInfo], bool], category: DocTypeCategory) -> None:
        self._rules.insert(0, (predicate, category))

    def classify(self, info: DocTypeInfo) -> DocTypeCategory:
        if info.istable:
            return DocTypeCategory.CHILD_TABLE
        if info.issingle:
            return DocTypeCategory.SINGLE
        if info.is_virtual:
            return DocTypeCategory.VIRTUAL
        if info.name in _SYSTEM_NAMES or info.name.endswith(" Log"):
            return DocTypeCategory.SYSTEM
        for predicate, category in self._rules:
            if predicate(info):
                return category
        if info.name in _REFERENCE_NAMES:
            return DocTypeCategory.REFERENCE
        if info.name.endswith(" Settings"):
            return DocTypeCategory.CONFIGURATION
        if info.is_submittable:
            return DocTypeCategory.TRANSACTION
        if any(
            token in info.name.lower()
            for token in (
                "customer",
                "supplier",
                "item",
                "employee",
                "asset",
                "warehouse",
                "project",
            )
        ):
            return DocTypeCategory.MASTER
        return DocTypeCategory.UNKNOWN
