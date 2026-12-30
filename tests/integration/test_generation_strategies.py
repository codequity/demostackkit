from __future__ import annotations

from datetime import date

import pytest

from demostackkit.seeder.schema import DocTypeSchema, FieldSchema
from demostackkit.seeder.strategies import (
    GenerationContext,
    MasterDataStrategy,
    TransactionDataStrategy,
)


class FixedRandom:
    def choice(self, values):
        return values[0]

    def randint(self, a, b):
        return a

    def uniform(self, a, b):
        return a


@pytest.mark.integration
def test_master_strategy_populates_supported_fields_and_uses_cached_links() -> None:
    schema = DocTypeSchema(
        name="Customer", module="Selling", istable=False, is_submittable=False, autoname="",
        fields=(
            FieldSchema("customer_name", "Customer Name", "Data", required=True),
            FieldSchema("territory", "Territory", "Link", options="Territory", required=True),
            FieldSchema("disabled", "Disabled", "Check"),
        ),
    )
    payload = MasterDataStrategy(FixedRandom()).generate(
        schema, 2, GenerationContext(references={"Territory": ("All Territories",)})
    )
    assert payload["customer_name"] == "Demo Customer Name 0002"
    assert payload["territory"] == "All Territories"
    assert payload["disabled"] == 0
    assert "_unresolved_required_links" not in payload


@pytest.mark.integration
def test_master_strategy_reports_missing_required_link_without_fabricating_value() -> None:
    schema = DocTypeSchema(
        name="Supplier", module="Buying", istable=False, is_submittable=False, autoname="",
        fields=(FieldSchema("supplier_group", "Supplier Group", "Link", options="Supplier Group", required=True),),
    )
    payload = MasterDataStrategy(FixedRandom()).generate(schema, 1)
    assert payload["_unresolved_required_links"] == ["supplier_group"]
    assert "supplier_group" not in payload


@pytest.mark.integration
def test_transaction_strategy_includes_child_rows() -> None:
    schema = DocTypeSchema(
        name="Sales Order", module="Selling", istable=False, is_submittable=True, autoname="",
        fields=(FieldSchema("items", "Items", "Table", options="Sales Order Item", required=True),),
    )
    rows = [{"item_code": "ITEM-001", "qty": 2}]
    payload = TransactionDataStrategy(FixedRandom()).generate_transaction(
        schema, 1, child_rows={"Sales Order Item": rows}
    )
    assert payload["items"] == rows


@pytest.mark.integration
def test_transaction_strategy_rejects_child_doctype_as_parent() -> None:
    schema = DocTypeSchema("Sales Order Item", "Selling", True, False, "")
    with pytest.raises(ValueError, match="child DocType"):
        TransactionDataStrategy(FixedRandom()).generate_transaction(schema, 1)
