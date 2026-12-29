"""Conservative ERPNext master-data strategies.

These strategies intentionally avoid creating ledger-affecting transactions. They
set only low-risk defaults; Frappe controller validation remains authoritative.
"""

from __future__ import annotations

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


def default_erpnext_strategies() -> StrategyRegistry:
    """Return the conservative built-in registry for common ERPNext masters."""
    return StrategyRegistry([ERPNextMasterStrategy()])
