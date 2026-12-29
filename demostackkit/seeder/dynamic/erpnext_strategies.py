"""Conservative ERPNext master-data strategies.

These strategies intentionally avoid creating ledger-affecting transactions. They
set only low-risk defaults; Frappe controller validation remains authoritative.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from demostackkit.seeder.dynamic.field_generator import GenerationContext
from demostackkit.seeder.dynamic.metadata import DocTypeInfo
from demostackkit.seeder.dynamic.strategies import DocTypeStrategy, StrategyRegistry


class ERPNextMasterStrategy:
    """Safe defaults for simple ERPNext party and item masters."""

    _SUPPORTED = {"Customer", "Supplier", "Item"}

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
            # A non-stock master avoids creating inventory/accounting effects
            # before a scenario explicitly supplies warehouses and stock data.
            defaults = {
                "is_stock_item": 0,
                "is_fixed_asset": 0,
                "has_variants": 0,
                "is_customer_provided_item": 0,
                "is_sales_item": 1,
                "is_purchase_item": 1,
            }
        return {
            fieldname: value
            for fieldname, value in defaults.items()
            if fieldname in fields and fieldname not in values
        }

    def validate(
        self, metadata: DocTypeInfo, values: dict[str, Any], context: GenerationContext
    ) -> None:
        if metadata.name == "Customer" and values.get("is_internal_customer"):
            raise ValueError("Generic Customer strategy must not create internal customers")
        if metadata.name == "Supplier" and values.get("is_internal_supplier"):
            raise ValueError("Generic Supplier strategy must not create internal suppliers")
        if metadata.name == "Item" and values.get("is_stock_item"):
            raise ValueError("Generic Item strategy requires an explicit stock-item scenario")


def default_erpnext_strategies() -> StrategyRegistry:
    """Return the conservative built-in registry for common ERPNext masters."""
    return StrategyRegistry([ERPNextMasterStrategy()])
