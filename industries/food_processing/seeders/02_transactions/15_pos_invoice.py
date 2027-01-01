"""POS Invoices using the configured POS Profile.

ERPNext validates that the POS Opening Entry's period_start_date equals
today's container date (validate_pos_opening_entry).  We therefore create
the opening entry with period_start_date = today and post invoices on that
same day, backdating nothing.  Posting dates stay within the configured
date_range only as far as they can overlap today; all invoices are created
with posting_date = today so the open session validates.
"""
from __future__ import annotations
import json
from datetime import date, timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

# Equal distribution across all valid ERPNext POS Invoice statuses
_POS_INVOICE_STATUS_WEIGHTS = {"draft": 0.25, "submitted": 0.25, "cancelled": 0.25, "return": 0.25}

class POSInvoiceSeeder(BaseTransactionSeeder):
    label = "Food POS Invoices"
    priority = 245  # Late in selling flow
    _volume_attr = "pos_invoices"
    default_volume = 15

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("pos_profile_name"):
            errs.append("pos_profile_name not in cache — run POSProfileSeeder first")
        if not self.ctx.cache_get("fg_item_codes"):
            errs.append("fg_item_codes not in cache — run ItemSeeder first")
        if not self.ctx.cache_get("customer_names"):
            errs.append("customer_names not in cache — run CustomerSeeder first")
        return errs

    def run(self) -> None:
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        currency = self.ctx.cache_get("currency", self.ctx.industry_config.company.currency)
        pos_profile = self.ctx.cache_get("pos_profile_name", "FreshHarvest Retail")
        items = self.ctx.cache_get("fg_item_codes", [])
        customers = self.ctx.cache_get("customer_names", [])
        abbr = self.ctx.cache_get("company_abbr", self.ctx.industry_config.company.abbr)

        if not items or not customers:
            return

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)

        # ERPNext requires the POS Opening Entry period_start_date to equal
        # today's container date.  Use today so the open session validates.
        today = date.today()

        payload = json.dumps({
            "company": company,
            "currency": currency,
            "pos_profile": pos_profile,
            "items": items,
            "customers": customers,
            "abbr": abbr,
            "volume": self.volume,
            "today": today.isoformat(),
        })

        script = f"""
import json
from datetime import date

payload = json.loads('''{payload}''')
company = payload['company']
currency = payload['currency']
pos_profile = payload['pos_profile']
items = payload['items']
customers = payload['customers']
abbr = payload['abbr']
volume = payload['volume']
today = date.fromisoformat(payload['today'])
status_weights = {{"draft": 0.25, "submitted": 0.25, "cancelled": 0.25, "return": 0.25}}

import random as _random_module
rng = _random_module.Random({rng.randint(0, 2**32-1)})

# Get POS profile details
pos_doc = frappe.get_doc("POS Profile", pos_profile)
warehouse = pos_doc.warehouse
# Fall back to Finished Goods Store if POS warehouse has no stock
fg_warehouse = frappe.db.get_value("Warehouse", {{"company": company, "warehouse_name": "Finished Goods Store"}}, "name")
if fg_warehouse:
    fg_stock = frappe.db.get_value("Bin", {{"item_code": items[0], "warehouse": fg_warehouse}}, "actual_qty") or 0
    if fg_stock > 0:
        warehouse = fg_warehouse
price_list = pos_doc.selling_price_list

# Payment modes from POS profile
payment_modes = [pm.mode_of_payment for pm in pos_doc.payments]

# Cancel any existing open POS Opening Entry for this profile
existing = frappe.db.get_value(
    "POS Opening Entry",
    {{"pos_profile": pos_profile, "docstatus": 1, "pos_closing_entry": ["is", "not set"]}},
    "name"
)
if existing:
    oe = frappe.get_doc("POS Opening Entry", existing)
    try:
        oe.cancel()
    except Exception as e:
        print(f'WARN cancel POS Opening Entry: {{e}}')

# Also cancel any submitted-but-not-open entry so we start clean
all_entries = frappe.get_all(
    "POS Opening Entry",
    filters={{"pos_profile": pos_profile, "docstatus": 1}},
    fields=["name"]
)
for entry in all_entries:
    try:
        oe = frappe.get_doc("POS Opening Entry", entry.name)
        oe.cancel()
    except Exception as e:
        print(f'WARN cancel submitted POS Opening Entry {{entry.name}}: {{e}}')

# Create a fresh POS Opening Entry with period_start_date = today
cashier = frappe.db.get_value("User", {{"enabled": 1, "name": ["!=", "Guest"]}}, "name") or "Administrator"
opening_entry = frappe.get_doc({{
    'doctype': 'POS Opening Entry',
    'pos_profile': pos_profile,
    'company': company,
    'user': cashier,
    'posting_date': today.isoformat(),
    'posting_time': '09:00:00',
    'period_start_date': today.isoformat(),
    'period_end_date': today.isoformat(),
}})
opening_entry.append('balance_details', {{
    'mode_of_payment': 'Cash',
    'opening_amount': 0,
}})
opening_entry.insert(ignore_permissions=True)
opening_entry.submit()

# Create stock in FG warehouse for POS items - use Stock Entry with serial/batch numbers
# Use the same warehouse as POS Profile (which has company abbr suffix)
fg_wh = frappe.db.get_value("Warehouse", {{"company": company, "warehouse_name": "Finished Goods Store - " + abbr, "is_group": 0}}, "name")
if not fg_wh:
    fg_wh = frappe.db.get_value("Warehouse", {{"company": company, "warehouse_name": "Finished Goods Store", "is_group": 0}}, "name")
if fg_wh:
    for item_code in items:
        existing_stock = frappe.db.get_value("Bin", {{"item_code": item_code, "warehouse": fg_wh}}, "actual_qty") or 0
        if existing_stock < 10:  # Ensure at least 10 units per item
            uom = frappe.db.get_value("Item", item_code, "stock_uom") or "Nos"
            needed = 10 - existing_stock
            # Check if item has serial/batch tracking
            has_serial = frappe.db.get_value("Item", item_code, "has_serial_no") or 0
            has_batch = frappe.db.get_value("Item", item_code, "has_batch_no") or 0
            serial_series = frappe.db.get_value("Item", item_code, "serial_no_series") or ""
            batch_series = frappe.db.get_value("Item", item_code, "batch_number_series") or ""

            if has_serial:
                # Create serial numbers and stock entry with serial_nos
                serial_nos = []
                for i in range(needed):
                    sn = f"{{item_code}}-POS-{{frappe.generate_hash(length=8).upper()}}"
                    frappe.get_doc({{
                        'doctype': 'Serial No',
                        'serial_no': sn,
                        'item_code': item_code,
                        'warehouse': fg_wh,
                        'company': company,
                        'status': 'Active',
                    }}).insert(ignore_permissions=True)
                    serial_nos.append(sn)

                se = frappe.get_doc({{
                    'doctype': 'Stock Entry',
                    'stock_entry_type': 'Material Receipt',
                    'company': company,
                    'posting_date': today.isoformat(),
                    'items': [{{
                        'item_code': item_code,
                        'qty': needed,
                        'uom': uom,
                        'stock_uom': uom,
                        'conversion_factor': 1,
                        't_warehouse': fg_wh,
                        'basic_rate': frappe.db.get_value("Item", item_code, "valuation_rate") or 100,
                        'serial_no': "\\n".join(serial_nos),
                    }}],
                }})
                se.insert(ignore_permissions=True)
                se.submit()
            elif has_batch:
                # Create batch and stock entry with batch_no
                batch_name = f"{{item_code}}-BATCH-{{frappe.generate_hash(length=6).upper()}}"
                frappe.get_doc({{
                    'doctype': 'Batch',
                    'batch_id': batch_name,
                    'item': item_code,
                    'company': company,
                    'manufacturing_date': today.isoformat(),
                }}).insert(ignore_permissions=True)

                se = frappe.get_doc({{
                    'doctype': 'Stock Entry',
                    'stock_entry_type': 'Material Receipt',
                    'company': company,
                    'posting_date': today.isoformat(),
                    'items': [{{
                        'item_code': item_code,
                        'qty': needed,
                        'uom': uom,
                        'stock_uom': uom,
                        'conversion_factor': 1,
                        't_warehouse': fg_wh,
                        'basic_rate': frappe.db.get_value("Item", item_code, "valuation_rate") or 100,
                        'batch_no': batch_name,
                    }}],
                }})
                se.insert(ignore_permissions=True)
                se.submit()
            else:
                se = frappe.get_doc({{
                    'doctype': 'Stock Entry',
                    'stock_entry_type': 'Material Receipt',
                    'company': company,
                    'posting_date': today.isoformat(),
                    'items': [{{
                        'item_code': item_code,
                        'qty': needed,
                        'uom': uom,
                        'stock_uom': uom,
                        'conversion_factor': 1,
                        't_warehouse': fg_wh,
                        'basic_rate': frappe.db.get_value("Item", item_code, "valuation_rate") or 100,
                    }}],
                }})
                se.insert(ignore_permissions=True)
                se.submit()
    frappe.db.commit()

import sys
print(f'DEBUG: Created POS Opening Entry: {{opening_entry.name}} (period {{today.isoformat()}})', file=sys.stderr)
print(f'DEBUG: About to create {{volume}} POS Invoices', file=sys.stderr)

records = []
for _ in range(volume):
    customer = rng.choice(customers)
    posting_date = today.isoformat()

    chosen = rng.sample(items, min(rng.randint(1, 3), len(items)))
    lines = []
    for item_code in chosen:
        valuation = frappe.db.get_value("Item", item_code, "valuation_rate") or 100
        rate = round(valuation * rng.uniform(1.4, 1.8), 2)
        qty = 1
        lines.append({{
            "item_code": item_code,
            "qty": qty,
            "rate": rate,
            "uom": "Nos",
            "warehouse": warehouse,
        }})

    mode = rng.choice(payment_modes) if payment_modes else "Cash"
    total = sum(l["qty"] * l["rate"] for l in lines)

    # Assign state: draft, submitted, cancelled, or return
    status = rng.choices(
        list(status_weights.keys()),
        weights=list(status_weights.values()),
        k=1,
    )[0]

    records.append({{
        "customer": customer,
        "pos_profile": pos_profile,
        "company": company,
        "currency": currency,
        "posting_date": posting_date,
        "selling_price_list": price_list,
        "items": lines,
        "payments": [{{"mode_of_payment": mode, "amount": total}}],
        "status": status,
    }})

created = errors = 0
for r in records:
    try:
        pi = frappe.get_doc({{
            'doctype': 'POS Invoice',
            'company': company,
            'pos_profile': r['pos_profile'],
            'customer': r['customer'] or '',
            'currency': r['currency'],
            'posting_date': r['posting_date'],
            'selling_price_list': r['selling_price_list'],
            'update_stock': 0,
            'is_pos': 1,
            'items': r['items'],
            'payments': r['payments'],
        }})

        status = r.get('status', 'submitted')
        if status == 'draft':
            # Keep as draft (docstatus = 0)
            pi.insert(ignore_permissions=True)
        elif status == 'submitted':
            pi.insert(ignore_permissions=True)
            pi.submit()
        elif status == 'cancelled':
            pi.insert(ignore_permissions=True)
            pi.submit()
            pi.cancel()
        elif status == 'return':
            pi.insert(ignore_permissions=True)
            pi.submit()
            # Note: Return is typically created via POS Invoice Return, not by setting status
            # This creates a normal submitted invoice; return would need separate logic
        created += 1
    except Exception as e:
        import sys
        print(f'WARN POS Invoice: {{e}}')
        import traceback
        traceback.print_exc()
        errors += 1

frappe.db.commit()
print(f'POS Invoices: created={{created}}, errors={{errors}}')
"""
        self._exec(script)