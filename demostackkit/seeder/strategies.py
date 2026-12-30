"""Metadata-aware value strategies for dynamic DocType generation.

These strategies produce candidate values only. Link values are supplied by
ReferenceCache, and callers must still validate candidates against Frappe
before inserting documents.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any, Protocol

from demostackkit.seeder.schema import DocTypeSchema, FieldSchema


class ValueSource(Protocol):
    def choice(self, values: list[Any]) -> Any: ...
    def randint(self, a: int, b: int) -> int: ...
    def uniform(self, a: float, b: float) -> float: ...


@dataclass(frozen=True)
class GenerationContext:
    company: str = ""
    currency: str = "USD"
    today: date = field(default_factory=date.today)
    references: dict[str, tuple[Any, ...]] | None = None


class MasterDataStrategy:
    """Generate a conservative candidate payload from DocType metadata.

    Unknown mandatory Link fields are intentionally reported as unresolved
    rather than populated with fabricated names. This avoids creating invalid
    records and makes missing reference seeders visible to the caller.
    """

    SKIP_TYPES = {
        "Section Break", "Column Break", "Tab Break", "HTML", "Button",
        "Image", "Fold", "Heading", "Table", "Table MultiSelect",
    }

    def __init__(self, random: ValueSource) -> None:
        self.random = random

    def generate(
        self, schema: DocTypeSchema, index: int, context: GenerationContext | None = None
    ) -> dict[str, Any]:
        context = context or GenerationContext()
        values: dict[str, Any] = {}
        unresolved: list[str] = []

        for field in schema.fields:
            if field.hidden or field.read_only or field.fieldname in {"name", "owner"}:
                continue
            if field.fieldtype in self.SKIP_TYPES or field.fieldname in {
                "amended_from", "creation", "modified", "modified_by", "docstatus",
            }:
                continue
            if field.default not in (None, ""):
                continue
            if field.fieldtype == "Link":
                options = (context.references or {}).get(field.options, ())
                if options:
                    values[field.fieldname] = self.random.choice(list(options))
                elif field.required:
                    unresolved.append(field.fieldname)
                continue
            candidate = self._value(field, index, context)
            if candidate is not None:
                values[field.fieldname] = candidate

        if unresolved:
            values["_unresolved_required_links"] = unresolved
        return values

    def _value(self, field: FieldSchema, index: int, context: GenerationContext) -> Any:
        kind = field.fieldtype
        token = f"{index:04d}"
        if kind in {"Data", "Small Text", "Text", "Long Text", "Read Only"}:
            if field.fieldname in {"company"} and context.company:
                return context.company
            return f"Demo {field.label} {token}"
        if kind == "Select":
            options = [line.strip() for line in field.options.splitlines() if line.strip()]
            return options[0] if options else None
        if kind == "Check":
            return 0
        if kind in {"Int", "Rating"}:
            return index if kind == "Int" else 3
        if kind in {"Float", "Currency", "Percent"}:
            return round(100 + index * 7.5, 2)
        if kind == "Date":
            return (context.today - timedelta(days=index % 90)).isoformat()
        if kind == "Datetime":
            return f"{context.today.isoformat()} 10:00:00"
        if kind == "Time":
            return "10:00:00"
        if kind == "Email":
            return f"demo{token}@example.invalid"
        if kind == "Phone":
            return f"+1-555-01{index % 100:02d}"
        if kind == "Link":
            return None
        if kind == "Attach":
            return None
        if kind == "Color":
            return "#336699"
        if kind == "JSON":
            return "{}"
        if kind == "Duration":
            return 3600
        return None


class TransactionDataStrategy(MasterDataStrategy):
    """Generate parent transaction payloads including resolvable child tables."""

    def generate_transaction(
        self,
        schema: DocTypeSchema,
        index: int,
        context: GenerationContext | None = None,
        child_rows: dict[str, list[dict[str, Any]]] | None = None,
    ) -> dict[str, Any]:
        if schema.istable:
            raise ValueError(f"{schema.name} is a child DocType, not a transaction parent")
        payload = self.generate(schema, index, context)
        payload.pop("_unresolved_required_links", None)
        for field in schema.fields:
            if field.fieldtype == "Table" and child_rows and field.options in child_rows:
                payload[field.fieldname] = child_rows[field.options]
        return payload
