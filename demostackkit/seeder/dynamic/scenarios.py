"""App-level demo-data profiles and scenario-to-DocType selection."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from demostackkit.seeder.dynamic.metadata import DocTypeInfo, MetadataProvider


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
        "Supplier Group",
        "Supplier",
        "Warehouse",
        "Manufacturer",
        "Item",
        "Mode of Payment",
        "Operation",
        "Workstation",
        "Purchase Order",
        "Purchase Receipt",
        "Quality Inspection",
        "BOM",
        "Work Order",
        "Job Card",
        "Opportunity",
        "Quotation",
        "Sales Order",
        "Delivery Note",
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
        "Supplier Group": {
            "supplier_group_name": "Aahar Supplier Group {{index:03d}}",
            "parent_supplier_group": "All Supplier Groups",
            "is_group": 0,
        },
        "Supplier": {
            "supplier_name": "Aahar Foods Supplier {{index:03d}}",
            "supplier_type": "Company",
            "supplier_group": "Aahar Supplier Group {{index:03d}}",
            "country": "India",
            "restrict_to_companies": 0,
        },
        "Warehouse": {
            "warehouse_name": "Food Plant Warehouse {{index:03d}}",
            "parent_warehouse": "All Warehouses - {{company_abbr}}",
        },
        "Manufacturer": {
            "short_name": "Aahar Ingredient Manufacturer {{index:03d}}",
        },
        "Mode of Payment": {
            "mode_of_payment": "Food Payment Method {{index:03d}}",
        },
        "Project": {
            "project_name": "Aahar Food Production Project {{index:03d}}",
        },
        "Item": {
            "item_code": "FOOD-ITEM-{{index:04d}}",
            "item_name": "{{item_role}} {{index:04d}}",
            "item_group": "Products",
            "stock_uom": "Nos",
            "is_stock_item": 1,
            "retain_sample": 0,
            "default_warehouse": "Food Plant Warehouse {{last_index:03d}} - {{company_abbr}}",
            "is_fixed_asset": 0,
            "has_variants": 0,
            "is_sales_item": 1,
            "is_purchase_item": 1,
            "inspection_required_before_purchase": 1,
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
            "item": "FOOD-ITEM-0050",
            "quantity": 100,
            "currency": "INR",
            "conversion_rate": 1,
            "is_active": 1,
            "is_default": 0,
            "with_operations": 1,
            "process_loss_percentage": 0,
            "process_loss_qty": 0,
            "items": [
                {
                    "item_code": "FOOD-ITEM-0001",
                    "qty": 25,
                    "uom": "Nos",
                    "stock_uom": "Nos",
                    "conversion_factor": 1,
                    "rate": 100,
                }
            ],
            "operations": [
                {
                    "operation": "Food Mixing 050",
                    "workstation": "Food Production Line 050",
                    "sequence_id": 1,
                    "batch_size": 1,
                    "time_in_mins": 30,
                }
            ],
        },
        "Work Order": {
            "production_item": "FOOD-ITEM-0050",
            "qty": 100,
            "wip_warehouse": "Food Plant Warehouse 050 - {{company_abbr}}",
            "fg_warehouse": "Food Plant Warehouse 050 - {{company_abbr}}",
        },
        "Job Card": {},
        "Quality Inspection": {
            "inspection_type": "Incoming",
            "reference_type": "Purchase Receipt",
            "item_code": "FOOD-ITEM-0001",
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
                    "cost_center": "Main - {{company_abbr}}",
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
                    "cost_center": "Main - {{company_abbr}}",
                    "warehouse": "Food Plant Warehouse {{last_index:03d}} - {{company_abbr}}",
                }
            ],
        },
        "Purchase Order": {
            "buying_price_list": "Standard Buying",
            "conversion_rate": 1,
            "items": [
                {
                    "item_code": "FOOD-ITEM-0001",
                    "qty": 25,
                    "uom": "Nos",
                    "stock_uom": "Nos",
                    "conversion_factor": 1,
                    "cost_center": "Main - {{company_abbr}}",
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
                    "cost_center": "Main - {{company_abbr}}",
                }
            ],
        },
        "Purchase Receipt": {
            "conversion_rate": 1,
            "items": [
                {
                    "item_code": "FOOD-ITEM-0001",
                    "qty": 25,
                    "received_qty": 25,
                    "rejected_qty": 0,
                    "uom": "Nos",
                    "stock_uom": "Nos",
                    "conversion_factor": 1,
                    "cost_center": "Main - {{company_abbr}}",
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


# Framework and site-configuration records are not demo business data. They
# are either provisioned by Frappe/ERPNext or have global side effects.
NON_DEMO_DOCTYPES = {
    "Account",
    "Company",
    "Currency",
    "Country",
    "UOM",
    "UOM Category",
    "Fiscal Year",
    "DocType",
    "DocField",
    "DocPerm",
    "Module Def",
    "User",
    "Role",
    "Role Profile",
    "Has Role",
    "Version",
    "File",
    "Comment",
    "Communication",
    "Activity Log",
    "Error Log",
    "Scheduled Job Type",
    "Patch Log",
    "Installed Applications",
    "DefaultValue",
    "System Settings",
    "Website Settings",
    "Global Defaults",
    "Deleted Document",
    "Report",
    "Print Format",
    "Workspace",
    "Workspace Link",
    "Dashboard",
    "Dashboard Chart",
    "Dashboard Chart Field",
    "Number Card",
    "Custom Field",
    "Property Setter",
    "Client Script",
    "Server Script",
    "Notification",
    "Email Account",
    "Email Domain",
    "Email Queue",
    "Email Template",
    "Webhook",
    "OAuth Client",
    "OAuth Bearer Token",
    "Access Log",
    "Data Import",
    "Data Export",
    "Assignment Rule",
    "Workflow",
    "Workflow State",
    "Workflow Action",
    "Workflow Document State",
    "Workflow Transition",
    "DocShare",
    "User Permission",
    "Permission Log",
    "Scheduled Job Log",
    "RQ Job",
    "RQ Worker",
    "RQ Queue",
    "Translation",
    "Language",
}


def resolve_app_doctypes(
    provider: MetadataProvider,
    apps: list[str],
    scenario: str | None = None,
    records_per_doctype: int = 50,
    *,
    modules: list[str] | None = None,
    supported_submittable: set[str] | None = None,
) -> tuple[dict[str, int], dict[str, dict[str, Any]]]:
    """Resolve app-owned business DocTypes, optionally applying a named preset.

    With no scenario, all eligible standalone business DocTypes owned by the
    selected apps are included. Site configuration, framework internals,
    child tables, Single and virtual DocTypes are deliberately excluded.
    Submittable DocTypes are included only when an installed strategy supports
    them, avoiding dozens of predictable controller-validation failures.
    """
    if not apps or any(not isinstance(app, str) or not app.strip() for app in apps):
        raise ValueError("apps must contain at least one non-empty Frappe app name")
    if isinstance(records_per_doctype, bool) or records_per_doctype < 1:
        raise ValueError("records_per_doctype must be positive")
    selected_apps = {app.strip().lower().replace("-", "_") for app in apps}
    selected_modules = (
        {module.strip().lower() for module in modules if module.strip()} if modules else None
    )
    available: dict[str, DocTypeInfo] = {}
    for name in provider.list_doctypes():
        info = provider.get_doctype(name)
        app = info.app.strip().lower().replace("-", "_")
        if app not in selected_apps:
            continue
        if info.istable or info.issingle or info.is_virtual or info.name in NON_DEMO_DOCTYPES:
            continue
        if selected_modules is not None and info.module.strip().lower() not in selected_modules:
            continue
        if (
            info.is_submittable
            and supported_submittable is not None
            and info.name not in supported_submittable
        ):
            continue
        available[name.lower()] = info

    if scenario:
        definition = SCENARIOS.get(scenario.strip().lower())
        if definition is None:
            raise ValueError(
                f"Unknown scenario {scenario!r}. Available scenarios: "
                f"{', '.join(sorted(SCENARIOS))}"
            )
        missing = [name for name in definition.doctypes if name.lower() not in available]
        if missing:
            raise ValueError(
                "Selected app(s) do not provide all DocTypes required by scenario "
                f"{definition.name}: {', '.join(missing)}. "
                "Install the required app or choose an app set containing ERPNext."
            )
        requested = {
            available[name.lower()].name: records_per_doctype for name in definition.doctypes
        }
        overrides = {
            available[name.lower()].name: values
            for name, values in definition.overrides.items()
            if name.lower() in available
        }
        return requested, overrides

    if not available:
        module_note = f" in modules {', '.join(modules)}" if modules else ""
        raise ValueError(
            f"No eligible business DocTypes found for app(s) {', '.join(apps)}{module_note}. "
            "Check installed app ownership and module selection."
        )
    requested = {
        info.name: records_per_doctype
        for info in sorted(
            available.values(),
            key=lambda item: (item.is_submittable, item.module, item.name),
        )
    }
    return requested, {}
