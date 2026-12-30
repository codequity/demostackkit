"""Auditable field/DocType generation coverage reports."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from demostackkit.seeder.dynamic.metadata import DocTypeInfo


@dataclass(frozen=True)
class FieldCoverage:
    doctype: str
    fieldname: str
    fieldtype: str
    covered: bool
    required: bool
    reason: str = ""


@dataclass
class CoverageReport:
    fields: list[FieldCoverage] = field(default_factory=list)
    discovered_doctypes: set[str] = field(default_factory=set)
    created_doctypes: set[str] = field(default_factory=set)
    errors: list[str] = field(default_factory=list)

    def add_doctype(
        self, info: DocTypeInfo, generated: dict[str, Any], reasons: dict[str, str] | None = None
    ) -> None:
        self.discovered_doctypes.add(info.name)
        reasons = reasons or {}
        ignored = {"Section Break", "Column Break", "Tab Break", "HTML", "Button", "Image"}
        for item in info.fields:
            if item.hidden or item.read_only or item.fieldtype in ignored:
                continue
            value = generated.get(item.fieldname)
            covered = item.fieldname in generated and value not in (None, "", [], {})
            self.fields.append(
                FieldCoverage(
                    info.name,
                    item.fieldname,
                    item.fieldtype,
                    covered,
                    item.required,
                    reasons.get(item.fieldname, "" if covered else "No generated value"),
                )
            )

    def mark_created(self, doctype: str) -> None:
        self.created_doctypes.add(doctype)

    @property
    def total_fields(self) -> int:
        return len(self.fields)

    @property
    def covered_fields(self) -> int:
        return sum(item.covered for item in self.fields)

    @property
    def coverage_percent(self) -> float:
        return 100.0 if not self.fields else round(self.covered_fields * 100 / self.total_fields, 2)

    @property
    def missing_required(self) -> tuple[FieldCoverage, ...]:
        return tuple(item for item in self.fields if item.required and not item.covered)

    @property
    def complete(self) -> bool:
        return (
            not self.missing_required
            and not self.errors
            and self.created_doctypes.issuperset(self.discovered_doctypes)
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "coverage_percent": self.coverage_percent,
            "total_fields": self.total_fields,
            "covered_fields": self.covered_fields,
            "missing_required": [
                f"{item.doctype}.{item.fieldname}" for item in self.missing_required
            ],
            "discovered_doctypes": sorted(self.discovered_doctypes),
            "created_doctypes": sorted(self.created_doctypes),
            "errors": list(self.errors),
            "complete": self.complete,
        }

    def assert_complete(self) -> None:
        if not self.complete:
            raise RuntimeError(f"Demo data coverage incomplete: {self.as_dict()}")
