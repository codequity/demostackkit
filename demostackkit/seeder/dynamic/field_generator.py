"""Deterministic candidate field generation; document lifecycle remains in Frappe."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any

from demostackkit.seeder.dynamic.metadata import FieldInfo


@dataclass
class GenerationContext:
    rng: Any
    industry: str = "general"
    scenario: str = "demo"
    company: str = ""
    record_index: int = 0
    reference_date: date = field(default_factory=date.today)
    link_resolver: Callable[[str, FieldInfo], Any] | None = None
    values: dict[str, Any] = field(default_factory=dict)
    # Caller-supplied values are kept separate from generated candidates so
    # domain strategies can safely override unsafe metadata defaults.
    explicit_values: dict[str, Any] = field(default_factory=dict)
    # Names created or resolved during a run are shared across document contexts.
    reference_cache: dict[str, list[str]] = field(default_factory=dict)


@dataclass(frozen=True)
class GenerationResult:
    value: Any = None
    supported: bool = True
    reason: str = ""


class FieldGeneratorRegistry:
    """Generate scalar candidates and allow installed apps to register plugins."""

    def __init__(self) -> None:
        self._custom: dict[str, Callable[[FieldInfo, GenerationContext], GenerationResult]] = {}

    def register(
        self, fieldtype: str, generator: Callable[[FieldInfo, GenerationContext], GenerationResult]
    ) -> None:
        self._custom[fieldtype] = generator

    def generate(self, info: FieldInfo, ctx: GenerationContext) -> GenerationResult:
        if info.fieldtype in self._custom:
            return self._custom[info.fieldtype](info, ctx)
        rng, ft = ctx.rng, info.fieldtype
        if info.default not in (None, ""):
            if ft == "Date" and isinstance(info.default, str):
                date_default = info.default.strip().lower()
                if date_default == "today":
                    return GenerationResult(ctx.reference_date)
                if date_default == "tomorrow":
                    return GenerationResult(ctx.reference_date + timedelta(days=1))
                if date_default == "yesterday":
                    return GenerationResult(ctx.reference_date - timedelta(days=1))
            if ft == "Datetime" and isinstance(info.default, str):
                if info.default.strip().lower() == "now":
                    return GenerationResult(datetime.combine(ctx.reference_date, time.min))
            if ft == "Time" and isinstance(info.default, str):
                if info.default.strip().lower() == "now":
                    return GenerationResult(time(hour=9))
            # Frappe DocField defaults are often serialized as strings, including
            # numeric defaults such as "0" and "1". Preserve field semantics.
            if ft == "Check":
                return GenerationResult(int(float(info.default)))
            if ft == "Int":
                return GenerationResult(int(float(info.default)))
            if ft in {"Float", "Currency", "Percent", "Rating"}:
                return GenerationResult(float(info.default))
            return GenerationResult(info.default)
        if ft == "Check":
            # Keep generic demo records in the safe/disabled state; enabling
            # app-specific flags can impose accounting and inventory invariants.
            return GenerationResult(0)
        if ft == "Select":
            choices = [
                value.strip()
                for value in info.options.replace("\\n", "\n").splitlines()
                if value.strip()
            ]
            return (
                GenerationResult(rng.choice(choices))
                if choices
                else GenerationResult(supported=False, reason="Select has no options")
            )
        if ft in {"Int", "Float", "Currency", "Percent", "Rating"}:
            return GenerationResult(
                rng.randint(1, 100) if ft == "Int" else round(rng.uniform(1, 100), 2)
            )
        if ft == "Date":
            if info.fieldname.lower() in {
                "delivery_date",
                "schedule_date",
                "valid_till",
                "due_date",
                "expected_delivery_date",
            }:
                return GenerationResult(ctx.reference_date + timedelta(days=rng.randint(1, 90)))
            return GenerationResult(ctx.reference_date - timedelta(days=rng.randint(1, 180)))
        if ft == "Datetime":
            generated = ctx.reference_date - timedelta(days=rng.randint(1, 180))
            return GenerationResult(datetime.combine(generated, time(hour=rng.randint(8, 17))))
        if ft == "Time":
            return GenerationResult(time(hour=rng.randint(8, 17)))
        if ft == "Link":
            if ctx.link_resolver:
                value = ctx.link_resolver(info.options, info)
                return (
                    GenerationResult(value)
                    if value
                    else GenerationResult(supported=False, reason=f"No valid {info.options} record")
                )
            return GenerationResult(supported=False, reason="Link resolver is not configured")
        if ft == "Dynamic Link":
            return GenerationResult(
                supported=False, reason="Dynamic Link requires its controlling DocType field"
            )
        if ft in {"Data", "Small Text", "Text", "Long Text", "Markdown Editor", "Code"}:
            fieldname = info.fieldname.lower()
            validation_type = info.options.strip().lower()
            if "email" in fieldname or validation_type == "email":
                return GenerationResult(f"demo{rng.randint(1000, 9999)}@example.com")
            if validation_type == "phone" or any(
                token in fieldname for token in ("phone", "mobile", "fax")
            ):
                return GenerationResult(f"+1555{rng.randint(1000000, 9999999)}")
            if validation_type == "url" or any(
                token in fieldname for token in ("website", "url", "webhook")
            ):
                return GenerationResult(f"https://example.com/{rng.randint(1000, 9999)}")
            if fieldname in {"customer_name", "supplier_name", "employee_name", "contact_name"}:
                first_names = [
                    "Aarav",
                    "Aditi",
                    "Ananya",
                    "Arjun",
                    "Diya",
                    "Ishaan",
                    "Kavya",
                    "Meera",
                    "Neha",
                    "Rohan",
                    "Sanjay",
                    "Tanvi",
                    "Vihaan",
                    "Zoya",
                ]
                last_names = [
                    "Sharma",
                    "Rao",
                    "Patel",
                    "Nair",
                    "Iyer",
                    "Reddy",
                    "Kulkarni",
                    "Mehta",
                    "Kapoor",
                    "Desai",
                    "Menon",
                    "Joshi",
                    "Banerjee",
                    "Khan",
                ]
                return GenerationResult(f"{rng.choice(first_names)} {rng.choice(last_names)}")
            if fieldname in {"alias", "customer_alias", "supplier_alias"}:
                related_name = (
                    ctx.values.get("customer_name")
                    or ctx.values.get("supplier_name")
                    or ctx.values.get("employee_name")
                    or ctx.values.get("contact_name")
                )
                if related_name:
                    return GenerationResult(str(related_name))
            if fieldname in {"company_name", "organization_name"}:
                names = ["Aarohan Foods", "BluePeak Traders", "Cedar Retail", "Namma Supplies"]
                return GenerationResult(rng.choice(names))
            value = f"Demo {info.label or info.fieldname} {rng.randint(1000, 9999)}"
            return GenerationResult(value[: info.length] if info.length else value)
        if ft in {"Table", "Table MultiSelect"}:
            return GenerationResult(
                supported=False, reason="Child rows require parent-document generation"
            )
        if ft in {"Section Break", "Column Break", "Tab Break", "HTML", "Button", "Image"}:
            return GenerationResult(supported=False, reason="Non-persisted presentation field")
        return GenerationResult(
            supported=False, reason=f"No generator registered for field type {ft!r}"
        )
