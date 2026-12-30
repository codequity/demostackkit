"""Conservative ERPNext master-data and draft-transaction strategies.

These strategies intentionally avoid creating ledger-affecting transactions. They
set only low-risk defaults; Frappe controller validation remains authoritative.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

from demostackkit.seeder.dynamic.field_generator import GenerationContext
from demostackkit.seeder.dynamic.metadata import DocTypeInfo
from demostackkit.seeder.dynamic.strategies import StrategyRegistry


class ERPNextMasterStrategy:
    """Safe defaults for simple ERPNext party and item masters."""

    _SUPPORTED = {"Customer", "Supplier", "Item", "Address"}

    def supports(self, doctype: str, metadata: DocTypeInfo) -> bool:
        return doctype in self._SUPPORTED

    def dependencies(self, metadata: DocTypeInfo) -> list[str]:
        # Mandatory Link fields are already discovered from metadata. No
        # speculative reverse associations or optional child rows are added.
        return []

    def generate(
        self, metadata: DocTypeInfo, values: dict[str, Any], context: GenerationContext
    ) -> dict[str, Any]:
        fields = {field.fieldname: field for field in metadata.fields}
        defaults: dict[str, Any] = {}
        if metadata.name == "Customer":
            defaults = {
                "customer_type": "Company",
                "is_internal_customer": 0,
                "disabled": 0,
                "restrict_to_companies": 0,
            }
        elif metadata.name == "Supplier":
            defaults = {
                "supplier_type": "Company",
                "is_internal_supplier": 0,
                "disabled": 0,
                "restrict_to_companies": 0,
            }
        elif metadata.name == "Item":
            # A plain item master must not accidentally become a variant
            # template. ERPNext requires a populated Attributes child table
            # whenever has_variants or variant_of is set.
            defaults = {
                "is_stock_item": 0,
                "is_fixed_asset": 0,
                "has_variants": 0,
                "variant_of": "",
                "is_customer_provided_item": 0,
                "is_sales_item": 1,
                "is_purchase_item": 1,
                "restrict_to_companies": 0,
            }
        elif metadata.name == "Address":
            # ERPNext's Address controller requires a Company row in Links
            # when this flag is enabled. Generic addresses are not company
            # addresses unless the caller explicitly requests that scenario.
            defaults = {"is_your_company_address": 0}
        return {
            fieldname: value
            for fieldname, value in defaults.items()
            if fieldname in fields and fieldname not in context.explicit_values
        }

    def validate(
        self, metadata: DocTypeInfo, values: dict[str, Any], context: GenerationContext
    ) -> None:
        # Preserve explicit business scenarios, but fail early with a useful
        # explanation when an Item variant is missing its required attributes.
        if metadata.name == "Item":
            variant_enabled = bool(values.get("has_variants") or values.get("variant_of"))
            uses_item_attributes = values.get("variant_based_on") in (None, "", "Item Attribute")
            if variant_enabled and uses_item_attributes and not values.get("attributes"):
                raise ValueError(
                    "Item variants require at least one valid Attributes row. "
                    "Supply doctype_overrides.Item.attributes with existing Item Attribute "
                    "records, or leave has_variants and variant_of disabled for a plain Item."
                )
        if metadata.name == "Address" and values.get("is_your_company_address"):
            company_linked = any(
                row.get("link_doctype") == "Company" and row.get("link_name")
                for row in values.get("links", [])
                if isinstance(row, dict)
            )
            if not company_linked:
                raise ValueError(
                    "Company Address requires a Links row with link_doctype='Company' "
                    "and link_name set to an existing Company."
                )


class ERPNextTransactionStrategy:
    """Prepare coherent draft selling and buying documents from live ERPNext metadata."""

    _SUPPORTED = {"Quotation", "Sales Order", "Purchase Order", "Delivery Note", "Purchase Receipt"}

    def supports(self, doctype: str, metadata: DocTypeInfo) -> bool:
        return doctype in self._SUPPORTED

    def dependencies(self, metadata: DocTypeInfo) -> list[str]:
        # Customer/Supplier/Item and other mandatory Link dependencies are
        # resolved from live metadata by the executor.
        return []

    def generate(
        self, metadata: DocTypeInfo, values: dict[str, Any], context: GenerationContext
    ) -> dict[str, Any]:
        fields = {field.fieldname for field in metadata.fields}
        defaults: dict[str, Any] = {}
        delivery_field = {
            "Quotation": "valid_till",
            "Sales Order": "delivery_date",
            "Purchase Order": "schedule_date",
        }.get(metadata.name)
        if (
            delivery_field
            and delivery_field in fields
            and delivery_field not in context.explicit_values
        ):
            defaults[delivery_field] = (context.reference_date + timedelta(days=7)).isoformat()
        if metadata.name in {"Sales Order", "Purchase Order"}:
            if "from_date" in fields and "from_date" not in context.explicit_values:
                defaults["from_date"] = context.reference_date.isoformat()
            if "to_date" in fields and "to_date" not in context.explicit_values:
                start_value = (
                    context.explicit_values.get("from_date")
                    or values.get("from_date")
                    or defaults.get("from_date")
                    or context.reference_date.isoformat()
                )
                start_date = date.fromisoformat(str(start_value))
                defaults["to_date"] = (start_date + timedelta(days=30)).isoformat()
        return {key: value for key, value in defaults.items() if key not in context.explicit_values}

    def validate(
        self, metadata: DocTypeInfo, values: dict[str, Any], context: GenerationContext
    ) -> None:
        party_field = {
            "Quotation": "party_name",
            "Sales Order": "customer",
            "Purchase Order": "supplier",
            "Delivery Note": "customer",
            "Purchase Receipt": "supplier",
        }[metadata.name]
        if metadata.name in {"Sales Order", "Purchase Order"}:
            from_date = values.get("from_date")
            to_date = values.get("to_date")
            if from_date and to_date and str(to_date) < str(from_date):
                raise ValueError(f"{metadata.name} to_date cannot be before from_date")
        if not values.get(party_field):
            raise ValueError(f"{metadata.name} requires a valid {party_field} Link")
        if not values.get("company"):
            raise ValueError(f"{metadata.name} requires a valid company Link")
        items = values.get("items")
        if not isinstance(items, list) or not items:
            raise ValueError(
                f"{metadata.name} requires at least one valid item row; "
                "the Items child table must be generated from live metadata."
            )
        for index, item in enumerate(items, start=1):
            if not isinstance(item, dict) or not item.get("item_code"):
                raise ValueError(f"{metadata.name} item row {index} requires an Item Link")
            try:
                quantity = float(item.get("qty", item.get("received_qty", 0)))
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"{metadata.name} item row {index} has an invalid quantity"
                ) from exc
            if quantity <= 0:
                raise ValueError(f"{metadata.name} item row {index} quantity must be positive")


class ERPNextManufacturingStrategy:
    """Create internally consistent draft manufacturing and quality documents."""

    _SUPPORTED = {"BOM", "Work Order", "Job Card", "Quality Inspection"}

    def supports(self, doctype: str, metadata: DocTypeInfo) -> bool:
        return doctype in self._SUPPORTED

    def dependencies(self, metadata: DocTypeInfo) -> list[str]:
        return []

    def generate(
        self, metadata: DocTypeInfo, values: dict[str, Any], context: GenerationContext
    ) -> dict[str, Any]:
        return {}

    def validate(
        self, metadata: DocTypeInfo, values: dict[str, Any], context: GenerationContext
    ) -> None:
        if metadata.name == "BOM":
            if not values.get("item") or not values.get("company") or not values.get("currency"):
                raise ValueError("BOM requires production Item, Company and Currency")
            items = values.get("items")
            if not isinstance(items, list) or not items:
                raise ValueError("BOM requires at least one raw-material item row")
            for row in items:
                if not row.get("item_code") or float(row.get("qty", 0)) <= 0:
                    raise ValueError("BOM raw-material rows require Item and positive quantity")
        elif metadata.name == "Work Order":
            if not values.get("production_item") or not values.get("bom_no"):
                raise ValueError("Work Order requires a production Item and BOM")
            if not values.get("company") or float(values.get("qty", 0)) <= 0:
                raise ValueError("Work Order requires Company and positive production quantity")
        elif metadata.name == "Job Card":
            for fieldname in ("work_order", "workstation", "operation", "company"):
                if not values.get(fieldname):
                    raise ValueError(f"Job Card requires {fieldname}")
        elif metadata.name == "Quality Inspection":
            for fieldname in ("inspection_type", "reference_type", "reference_name", "item_code"):
                if not values.get(fieldname):
                    raise ValueError(f"Quality Inspection requires {fieldname}")
            if float(values.get("sample_size", 0)) <= 0:
                raise ValueError("Quality Inspection sample_size must be positive")


class ERPNextProjectStrategy:
    """Generate coherent project date ranges instead of independent random dates."""

    def supports(self, doctype: str, metadata: DocTypeInfo) -> bool:
        return doctype == "Project"

    def dependencies(self, metadata: DocTypeInfo) -> list[str]:
        return []

    def generate(
        self, metadata: DocTypeInfo, values: dict[str, Any], context: GenerationContext
    ) -> dict[str, Any]:
        fields = {field.fieldname for field in metadata.fields}
        start = context.reference_date
        end = start + timedelta(days=30)
        defaults: dict[str, Any] = {}
        if "expected_start_date" in fields and "expected_start_date" not in context.explicit_values:
            defaults["expected_start_date"] = start.isoformat()
        if "expected_end_date" in fields and "expected_end_date" not in context.explicit_values:
            defaults["expected_end_date"] = end.isoformat()
        return defaults

    def validate(
        self, metadata: DocTypeInfo, values: dict[str, Any], context: GenerationContext
    ) -> None:
        start = values.get("expected_start_date")
        end = values.get("expected_end_date")
        if start and end and str(end) <= str(start):
            raise ValueError("Project expected_end_date must be after expected_start_date")


def default_erpnext_strategies() -> StrategyRegistry:
    """Return built-in strategies for common masters and draft selling/buying documents."""
    return StrategyRegistry(
        [
            ERPNextMasterStrategy(),
            ERPNextTransactionStrategy(),
            ERPNextManufacturingStrategy(),
            ERPNextProjectStrategy(),
        ]
    )
