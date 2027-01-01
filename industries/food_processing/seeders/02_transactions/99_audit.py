"""Final audit: verify all requested DocTypes have expected records and business validity."""
from __future__ import annotations
import json
from demostackkit.seeder.base import BaseTransactionSeeder


class FoodProcessingAuditSeeder(BaseTransactionSeeder):
    label = "Food Processing Completeness Audit"
    priority = 299  # Run last
    required = False  # Don't abort on audit findings, just report

    REQUIRED_DOCTYPES = [
        # Buying & Selling
        "Material Request",
        "Request for Quotation",
        "Supplier Quotation",
        "Purchase Order",
        "Quotation",
        "Pricing Rule",
        # POS
        "POS Profile",
        "POS Invoice",
        "POS Settings",
        # Assets
        "Asset Repair",
        # Quality Management
        "Quality Goal",
        "Quality Procedure",
        "Quality Review",
        "Non Conformance",
        "Quality Action",
        "Quality Meeting",
        "Quality Feedback",
        "Quality Feedback Template",
        # Projects & Timesheets
        "Project",
        "Task",
        "Timesheet",
        # Subcontracting
        "Subcontracting BOM",
        "Subcontracting Order",
        "Subcontracting Inward Order",
        "Subcontracting Receipt",
        # Stock
        "Warehouse",
    ]

    VOLUME_ATTRS = {
        "Material Request": "material_requests",
        "Request for Quotation": "rfqs",
        "Supplier Quotation": "supplier_quotations",
        "Purchase Order": "purchase_orders",
        "Quotation": "quotations",
        "Pricing Rule": "pricing_rules",
        "POS Profile": 1,  # singleton-ish
        "POS Invoice": "pos_invoices",
        "POS Settings": 1,
        "Asset Repair": "asset_repairs",
        "Quality Goal": 6,
        "Quality Procedure": 10,
        "Quality Review": "quality_reviews",
        "Non Conformance": "non_conformances",
        "Quality Action": "quality_actions",
        "Quality Meeting": "quality_meetings",
        "Quality Feedback": "quality_feedbacks",
        "Quality Feedback Template": 4,
        "Project": "projects",
        "Task": "tasks",
        "Timesheet": "timesheets",
        "Subcontracting BOM": "subcontracting_boms",
        "Subcontracting Order": "subcontracting_orders",
        "Subcontracting Inward Order": "subcontracting_inward_orders",
        "Subcontracting Receipt": "subcontracting_receipts",
        "Warehouse": 6,  # from master seeder
    }

    def run(self) -> None:
        cfg = self.ctx.industry_config
        company = self.ctx.cache_get("company_name", cfg.company.name)
        seed_cfg = cfg.seed
        volumes = seed_cfg.volumes

        report = {
            "doctype": [],
            "expected": [],
            "actual": [],
        }

        issues = []

        for dt in self.REQUIRED_DOCTYPES:
            expected = getattr(volumes, self.VOLUME_ATTRS.get(dt, dt.lower().replace(" ", "_")), 1) if isinstance(self.VOLUME_ATTRS.get(dt), str) else self.VOLUME_ATTRS.get(dt, 1)

            # Simple count check via _exec
            audit_script = f"""
import frappe
company = '{company}'
filters = {{"company": company}} if frappe.get_meta("{dt}").has_field("company") else {{}}

# Get count
if "{dt}" == "POS Settings":
    count = 1 if frappe.db.get_single_value("POS Settings", "invoice_type") else 0
else:
    count = frappe.db.count("{dt}", filters)

print("COUNT:" + str(count))
"""
            result = self._exec(audit_script)

            count = int(result.split("COUNT:")[1].splitlines()[0]) if "COUNT:" in result else 0

            report["doctype"].append(dt)
            report["expected"].append(expected)
            report["actual"].append(count)

            if count == 0 and expected > 0:
                issues.append(f"CRITICAL: {dt} has ZERO records (expected {expected})")
            elif count < expected:
                issues.append(f"WARNING: {dt} has {count} records (expected {expected})")

        # Print summary
        print("=" * 80)
        print("FOOD PROCESSING DEMO DATA COMPLETENESS AUDIT")
        print("=" * 80)
        print(f"{'DocType':<35} {'Expected':>8} {'Actual':>8}")
        print("-" * 80)
        for i, dt in enumerate(report["doctype"]):
            print(f"{dt:<35} {report['expected'][i]:>8} {report['actual'][i]:>8}")
        print("-" * 80)

        if issues:
            print(f"\nISSUES ({len(issues)}):")
            for issue in issues:
                print(f"  {issue}")
        else:
            print("\nALL CHECKS PASSED")

        # Fail if any critical DocType has zero records
        critical_zero = [i for i in issues if i.startswith("CRITICAL")]
        if critical_zero:
            raise SystemExit("Audit failed: critical DocTypes have zero records")
