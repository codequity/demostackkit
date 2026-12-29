"""App-level demo-data profiles and scenario-to-DocType selection."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from demostackkit.seeder.dynamic.metadata import MetadataProvider


@dataclass(frozen=True)
class ScenarioDefinition:
    """A named business scenario, scoped to app-owned standalone DocTypes."""

    name: str
    description: str
    doctypes: tuple[str, ...]
    overrides: dict[str, dict[str, Any]] = field(default_factory=dict)


FOOD_MANUFACTURING = ScenarioDefinition(
    name="food_manufacturing",
    description=(
        "Food manufacturing company with customers, suppliers, ingredients, finished goods, "
        "warehousing, CRM opportunities, quotations, sales and purchasing flows."
    ),
    doctypes=(
        "Customer",
        "Supplier",
        "Warehouse",
        "Manufacturer",
        "Item",
        "Mode of Payment",
        "Operation",
        "Workstation",
        "BOM",
        "Work Order",
        "Job Card",
        "Quality Inspection",
        "Opportunity",
        "Quotation",
        "Sales Order",
        "Purchase Order",
        "Delivery Note",
        "Purchase Receipt",
        "Project",
    ),
    overrides={
        "Customer": {
            "customer_name": "Aahar Foods Customer {{index:03d}}",
            "customer_type": "Company",
            "customer_group": "Commercial",
            "territory": "All Territories",
            "restrict_to_companies": 0,
        },
        "Supplier": {
            "supplier_name": "Aahar Foods Supplier {{index:03d}}",
            "supplier_type": "Company",
            "supplier_group": "Products",
            "country": "India",
            "restrict_to_companies": 0,
        },
        "Warehouse": {
            "warehouse_name": "Food Plant Warehouse {{index:03d}}",
            "parent_warehouse": "All Warehouses - {{company_abbr}}",
        },
        "Manufacturer": {
            "manufacturer_name": "Aahar Ingredient Manufacturer {{index:03d}}",
        },
        "Mode of Payment": {
            "mode_of_payment": "Food Payment Method {{index:03d}}",
        },
        "Project": {
            "project_name": "Aahar Food Production Project {{index:03d}}",
        },
        "Item": {
            "item_code": "FOOD-ITEM-{{index:04d}}",
            "item_name": "Food Manufacturing Item {{index:04d}}",
            "item_group": "Products",
            "stock_uom": "Nos",
            "is_stock_item": 1,
            "default_warehouse": "Food Plant Warehouse {{last_index:03d}} - {{company_abbr}}",
            "is_fixed_asset": 0,
            "has_variants": 0,
            "is_sales_item": 1,
            "is_purchase_item": 1,
            "restrict_to_companies": 0,
        },
        "Operation": {
            "name": "Food Mixing {{index:03d}}",
            "description": "Mixing operation for food production line {{index:03d}}",
        },
        "Workstation": {
            "workstation_name": "Food Production Line {{index:03d}}",
            "production_capacity": 100,
        },
        "BOM": {
            "item": "FOOD-ITEM-0001",
            "quantity": 100,
            "currency": "INR",
            "conversion_rate": 1,
            "is_active": 1,
            "is_default": 0,
            "items": [
                {
                    "item_code": "FOOD-ITEM-0002",
                    "qty": 25,
                    "uom": "Nos",
                    "rate": 100,
                }
            ],
            "operations": [
                {
                    "operation": "Food Mixing 050",
                    "time_in_mins": 30,
                }
            ],
        },
        "Work Order": {
            "production_item": "FOOD-ITEM-0001",
            "qty": 100,
            "wip_warehouse": "Food Plant Warehouse 050 - {{company_abbr}}",
            "fg_warehouse": "Food Plant Warehouse 050 - {{company_abbr}}",
        },
        "Job Card": {},
        "Quality Inspection": {
            "inspection_type": "Incoming",
            "reference_type": "Purchase Receipt",
            "item_code": "FOOD-ITEM-0050",
            "sample_size": 5,
            "inspected_by": "Administrator",
            "status": "Accepted",
        },
        "Opportunity": {
            "opportunity_from": "Customer",
            "opportunity_type": "Sales",
            "title": "Aahar Food Supply Opportunity {{index:03d}}",
        },
        "Quotation": {
            "quotation_to": "Customer",
            "selling_price_list": "Standard Selling",
            "conversion_rate": 1,
            "plc_conversion_rate": 1,
            "items": [
                {
                    "item_code": "FOOD-ITEM-{{last_index:04d}}",
                    "qty": 5,
                    "uom": "Nos",
                    "conversion_factor": 1,
                    "warehouse": "Food Plant Warehouse {{last_index:03d}} - {{company_abbr}}",
                }
            ],
        },
        "Sales Order": {
            "selling_price_list": "Standard Selling",
            "conversion_rate": 1,
            "plc_conversion_rate": 1,
            "items": [
                {
                    "item_code": "FOOD-ITEM-{{last_index:04d}}",
                    "qty": 10,
                    "uom": "Nos",
                    "conversion_factor": 1,
                    "warehouse": "Food Plant Warehouse {{last_index:03d}} - {{company_abbr}}",
                    "warehouse": "Food Plant Warehouse {{last_index:03d}} - {{company_abbr}}",
                }
            ],
        },
        "Purchase Order": {
            "buying_price_list": "Standard Buying",
            "conversion_rate": 1,
            "items": [
                {
                    "item_code": "FOOD-ITEM-{{last_index:04d}}",
                    "qty": 25,
                    "uom": "Nos",
                    "stock_uom": "Nos",
                    "conversion_factor": 1,
                    "base_rate": 100,
                    "base_amount": 2500,
                }
            ],
        },
        "Delivery Note": {
            "selling_price_list": "Standard Selling",
            "conversion_rate": 1,
            "plc_conversion_rate": 1,
            "items": [
                {
                    "item_code": "FOOD-ITEM-{{last_index:04d}}",
                    "qty": 5,
                    "uom": "Nos",
                    "stock_uom": "Nos",
                    "conversion_factor": 1,
                }
            ],
        },
        "Purchase Receipt": {
            "conversion_rate": 1,
            "items": [
                {
                    "item_code": "FOOD-ITEM-{{last_index:04d}}",
                    "qty": 25,
                    "received_qty": 25,
                    "rejected_qty": 0,
                    "uom": "Nos",
                    "stock_uom": "Nos",
                    "conversion_factor": 1,
                    "base_rate": 100,
                    "warehouse": "Food Plant Warehouse {{last_index:03d}} - {{company_abbr}}",
                }
            ],
        },
    },
)


SCENARIOS: dict[str, ScenarioDefinition] = {
    FOOD_MANUFACTURING.name: FOOD_MANUFACTURING,
}


def resolve_app_doctypes(
    provider: MetadataProvider,
    apps: list[str],
    scenario: str,
    records_per_doctype: int = 50,
) -> tuple[dict[str, int], dict[str, dict[str, Any]]]:
    """Resolve selected app-owned standalone DocTypes for a named scenario."""
    if not apps or any(not isinstance(app, str) or not app.strip() for app in apps):
        raise ValueError("apps must contain at least one non-empty Frappe app name")
    if records_per_doctype < 1:
        raise ValueError("records_per_doctype must be positive")
    definition = SCENARIOS.get(scenario.strip().lower())
    if definition is None:
        raise ValueError(
            f"Unknown scenario {scenario!r}. Available scenarios: {', '.join(sorted(SCENARIOS))}"
        )
    selected_apps = {app.strip().lower().replace("-", "_") for app in apps}
    available: dict[str, str] = {}
    for name in provider.list_doctypes():
        info = provider.get_doctype(name)
        app = info.app.strip().lower().replace("-", "_")
        if app in selected_apps and not (info.istable or info.issingle or info.is_virtual):
            available[name.lower()] = name
    missing = [name for name in definition.doctypes if name.lower() not in available]
    if missing:
        raise ValueError(
            "Selected app(s) do not provide all DocTypes required by scenario "
            f"{definition.name}: {', '.join(missing)}. "
            "Install the required app or choose an app set containing ERPNext."
        )
    requested = {available[name.lower()]: records_per_doctype for name in definition.doctypes}
    overrides = {
        available[name.lower()]: values
        for name, values in definition.overrides.items()
        if name.lower() in available
    }
    return requested, overrides
