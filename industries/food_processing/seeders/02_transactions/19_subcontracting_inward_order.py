"""Subcontracting Inward Orders (sales-side subcontracting)."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date


class SubcontractingInwardOrderSeeder(BaseTransactionSeeder):
    label = "Food Subcontracting Inward Orders"
    priority = 249
    _volume_attr = "subcontracting_inward_orders"
    default_volume = 5

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("customer_names"):
            errs.append("customer_names not in cache — run CustomerSeeder first")
        if not self.ctx.cache_get("fg_item_codes"):
            errs.append("fg_item_codes not in cache — run ItemSeeder first")
        return errs

    def run(self) -> None:
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        abbr = self.ctx.cache_get("company_abbr", self.ctx.industry_config.company.abbr)
        customers = self.ctx.cache_get("customer_names", [])
        items = self.ctx.cache_get("fg_item_codes", [])

        if not customers or not items:
            return

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        payload = json.dumps({
            "company": company,
            "abbr": abbr,
            "customers": customers,
            "items": items,
            "volume": self.volume,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "span": span,
        })

        script = f"""
import json
from datetime import timedelta, date

payload = json.loads('''{payload}''')
company = payload['company']
abbr = payload['abbr']
customers = payload['customers']
items = payload['items']
volume = payload['volume']
start = date.fromisoformat(payload['start'])
end = date.fromisoformat(payload['end'])
span = payload['span']

import random as _random_module
rng = _random_module.Random({rng.randint(0, 2**32-1)})

# Get submitted Sales Orders with FG items (exclude Closed status)
# SIO requires sales_order (mandatory on parent) and sales_order_item on items/service_items
so_names = frappe.get_all(
    "Sales Order",
    filters={{"docstatus": 1, "company": company, "status": ["!=", "Closed"]}},
    pluck="name"
)

# Ensure raw material items are flagged as customer-provided
raw_material_groups = ["Ingredients & Additives", "Fruits & Vegetables"]
for grp in raw_material_groups:
    rm_items = frappe.get_all("Item", filters={{"item_group": grp}}, pluck="name")
    for rm in rm_items:
        frappe.db.set_value("Item", rm, "is_customer_provided_item", 1)
frappe.db.commit()

# Get delivery warehouse (WIP/Work In Progress) for customer goods
delivery_warehouse = frappe.db.get_value(
    "Warehouse", {{"company": company, "warehouse_name": "Work In Progress", "is_group": 0}}, "name"
)

# Create/assign customer-specific warehouses for customer_warehouse field
customer_warehouse_map = {{}}
for cust in customers:
    wh = frappe.db.get_value("Warehouse", {{"customer": cust, "company": company, "is_group": 0}}, "name")
    if not wh:
        parent_wh = frappe.db.get_value(
            "Warehouse", {{"company": company, "warehouse_name": "Finished Goods", "is_group": 1}}, "name"
        )
        if not parent_wh:
            parent_wh = frappe.db.get_value(
                "Warehouse", {{"company": company, "warehouse_name": "All Warehouses", "is_group": 1}}, "name"
            )
        if parent_wh:
            wh_name = f"{{cust}} - Finished Goods"
            try:
                wh_doc = frappe.get_doc({{
                    "doctype": "Warehouse",
                    "warehouse_name": wh_name,
                    "company": company,
                    "customer": cust,
                    "parent_warehouse": parent_wh,
                    "is_group": 0,
                }})
                wh_doc.insert(ignore_permissions=True)
                wh = wh_doc.name
            except Exception:
                wh = frappe.db.get_value(
                    "Warehouse", {{"company": company, "is_group": 0}}, "name"
                )
    customer_warehouse_map[cust] = wh

import sys
print(f'DEBUG SIO: About to create {{volume}} Subcontracting Inward Orders', file=sys.stdout)
print(f'DEBUG SIO: sales_order_names count = {{len(so_names)}}', file=sys.stdout)
print(f'DEBUG SIO: customers = {{customers[:3]}}...', file=sys.stdout)
print(f'DEBUG SIO: items = {{items[:3]}}...', file=sys.stdout)
print(f'DEBUG SIO: customer_warehouse_map = {{customer_warehouse_map}}', file=sys.stdout)
print(f'DEBUG SIO: delivery_warehouse = {{delivery_warehouse}}', file=sys.stdout)

# Test: verify items list
print(f'DEBUG SIO: items type = {{type(items)}}, len = {{len(items)}}', file=sys.stdout)
if not items:
    print('ERROR: items list is empty!', file=sys.stdout)

# Test: check first customer
if customers:
    print(f'DEBUG SIO: first customer = {{customers[0]}}', file=sys.stdout)

# Test: check so_names
print(f'DEBUG SIO: so_names count = {{len(so_names)}}', file=sys.stdout)
if so_names:
    print(f'DEBUG SIO: first SO = {{so_names[0]}}', file=sys.stdout)

created = errors = 0
for _ in range(volume):
    customer = rng.choice(customers)
    customer_warehouse = customer_warehouse_map.get(customer)
    if not customer_warehouse:
        print(f'SKIP: No warehouse for customer {{customer}}', file=sys.stderr)
        continue
    date_val = start + timedelta(days=rng.randint(0, span))

    # Get Sales Orders for THIS customer with FG items matching our items
    eligible_so_items = []
    for so_name in so_names:
        so = frappe.get_doc("Sales Order", so_name)
        if so.customer != customer:
            continue
        for item in so.items:
            if item.item_code in items:
                # Check fg_item_qty (must be > 0 for subcontracting)
                # This field is used in ERPNext's validate_service_items for qty calculation
                fg_item_qty = getattr(item, 'fg_item_qty', 0) or 0
                if fg_item_qty <= 0:
                    # Set fg_item_qty to item.qty (1:1 service ratio) and update the SO item
                    fg_item_qty = item.qty or 1
                    frappe.db.set_value("Sales Order Item", item.name, "fg_item_qty", fg_item_qty)
                # Check pending qty = stock_qty - delivered_qty (for SIO, delivered is produced_qty)
                # Note: Sales Order item doesn't have produced_qty directly
                # We use delivered_qty as proxy for already processed
                # Guard against division by zero - item.qty could be 0
                so_qty = item.qty or 0
                if so_qty <= 0:
                    continue
                pending = so_qty - (item.delivered_qty or 0)
                if pending > 0:
                    eligible_so_items.append({{
                        "so_name": so_name,
                        "so_item_name": item.name,
                        "item_code": item.item_code,
                        "pending": pending,
                        "stock_uom": item.stock_uom,
                        "warehouse": item.warehouse,
                        "fg_item_qty": fg_item_qty,
                    }})

    if not eligible_so_items:
        print(f'No Sales Order items with pending qty for customer {{customer}} - skipping SIO', file=sys.stderr)
        continue

    # Pick 1 distinct SO item
    match = rng.choice(eligible_so_items)
    so_name = match["so_name"]
    so_item_ref = match["so_item_name"]
    item_code = match["item_code"]
    # delivery_warehouse for SIO should be the Work In Progress warehouse where subcontracted goods are received
    delivery_wh = delivery_warehouse
    qty_val = 1  # Keep it small to avoid exceeding pending

    try:
        scio = frappe.get_doc({{
            'doctype': 'Subcontracting Inward Order',
            'customer': customer,
            'sales_order': so_name,  # MANDATORY on parent
            'company': company,
            'currency': "INR",
            'transaction_date': date_val.isoformat(),
            'customer_warehouse': customer_warehouse,
            'items': [{{
                "item_code": item_code,
                "qty": qty_val,
                "bom": frappe.db.get_value("BOM", {{"item": item_code, "is_active": 1, "is_default": 1}}, "name"),
                "delivery_warehouse": delivery_wh,
                "stock_uom": match["stock_uom"],
                "conversion_factor": 1,
                "subcontracting_conversion_factor": 1,
                "sales_order_item": so_item_ref,  # Link to SO item
            }}],
            'service_items': [{{
                "item_code": item_code + "-SVC",  # Use service item code
                "qty": qty_val,
                "uom": match["stock_uom"],
                "fg_item": item_code,
                "fg_item_qty": qty_val,
                "sales_order_item": so_item_ref,  # Link to SO item
            }}],
        }})

        scio.insert(ignore_permissions=True)
        scio.submit()
        created += 1
        print(f'Created SIO for {{item_code}} linked to Sales Order {{so_name}}', file=sys.stderr)
    except Exception as e:
        import sys
        print(f'WARN Subcontracting Inward Order: {{e}}', file=sys.stdout)
        import traceback
        traceback.print_exc()
        # Get full traceback as string - use variable for newline to avoid f-string issues
        nl = "\\n"
        tb_str = traceback.format_exc().replace(nl, "\\\\n")
        print(f'DEBUG SIO FULL TRACEBACK: {{tb_str}}', file=sys.stdout)
        print(f'DEBUG SIO EXCEPTION: customer={{customer}}, so_name={{so_name}}, so_item_ref={{so_item_ref}}, item_code={{item_code}}, delivery_wh={{delivery_wh}}, customer_wh={{customer_warehouse}}, qty_val={{qty_val}}', file=sys.stdout)
        # Additional debug: check BOM quantity
        try:
            bom_qty = frappe.db.get_value("BOM", {{"item": item_code, "is_active": 1, "is_default": 1}}, "quantity")
            print(f'DEBUG SIO: BOM quantity for {{item_code}} = {{bom_qty}}', file=sys.stdout)
        except Exception as e2:
            print(f'DEBUG SIO: Could not get BOM quantity: {{e2}}', file=sys.stdout)
        errors += 1

frappe.db.commit()
print(f'Subcontracting Inward Orders: created={{created}}, errors={{errors}}')
"""
        self._exec(script)