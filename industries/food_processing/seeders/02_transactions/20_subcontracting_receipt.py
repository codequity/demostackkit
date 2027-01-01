"""Subcontracting Receipts for receiving subcontracted finished goods."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

class SubcontractingReceiptSeeder(BaseTransactionSeeder):
    label = "Food Subcontracting Receipts"
    priority = 250  # After Subcontracting Orders/Inward Orders
    _volume_attr = "subcontracting_receipts"
    default_volume = 5

    def validate(self) -> list[str]:
        return []

    def run(self) -> None:
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        abbr = self.ctx.cache_get("company_abbr", self.ctx.industry_config.company.abbr)

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        # All frappe queries must be inside the script
        payload = json.dumps({
            "company": company,
            "abbr": abbr,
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
volume = payload['volume']
start = date.fromisoformat(payload['start'])
end = date.fromisoformat(payload['end'])
span = payload['span']

# Get submitted subcontracting orders at runtime
sco_names = frappe.get_all(
    "Subcontracting Order", filters={{"docstatus": 1, "company": company}}, pluck="name"
)
scio_names = frappe.get_all(
    "Subcontracting Inward Order", filters={{"docstatus": 1, "company": company}}, pluck="name"
)

if not sco_names and not scio_names:
    print('Subcontracting Receipts: no source orders found')
    raise SystemExit(0)

# Warehouses
fg_warehouse = f"Finished Goods Store - {{abbr}}"
rejected_warehouse = frappe.db.get_value("Warehouse", {{"warehouse_name": "Rejected", "company": company}}, "name")
supplier_warehouse = None
for name in ["Precision Sub-Assemblies Pvt Ltd - Subcontract Store", "Alliance Contract Manufacturing Co - Subcontract Store"]:
    full = f"{{name}} - {{abbr}}"
    if frappe.db.exists("Warehouse", full):
        supplier_warehouse = full
        break

records = []
import random as _random_module
rng = _random_module.Random({rng.randint(0, 2**32-1)})

# Receipts against Subcontracting Orders (purchase-side)
for _ in range(min(volume, len(sco_names))):
    sco = rng.choice(sco_names)
    sco_doc = frappe.get_doc("Subcontracting Order", sco)
    date_val = start + timedelta(days=rng.randint(0, span))

    # Check pending qty per item to avoid over-limit
    items = []
    for item in sco_doc.items:
        # pending = ordered - already_received
        # Use received_qty from Subcontracting Order item
        received = item.received_qty or 0
        pending = (item.qty or 0) - received
        if pending <= 0:
            continue
        # Receive up to pending qty (not exceed)
        qty = min(pending, item.qty * rng.uniform(0.98, 1.0))
        items.append({{
            "item_code": item.item_code,
            "received_qty": round(qty, 2),
            "qty": item.qty,
            "warehouse": fg_warehouse,
            "subcontracting_order": sco,
            "subcontracting_order_item": item.name,
        }})

    supplied = []
    for supplied_item in sco_doc.supplied_items:
        # Check if RM item has serial/batch tracking
        rm_has_serial = frappe.db.get_value("Item", supplied_item.rm_item_code, "has_serial_no") or 0
        rm_has_batch = frappe.db.get_value("Item", supplied_item.rm_item_code, "has_batch_no") or 0
        consumed_qty = supplied_item.required_qty * rng.uniform(0.95, 1.0)

        supplied.append({{
            "main_item_code": supplied_item.main_item_code,
            "rm_item_code": supplied_item.rm_item_code,
            "required_qty": supplied_item.required_qty,
            "consumed_qty": consumed_qty,
            "subcontracting_order": sco,
        }})

        # Create serial/batch numbers for RM items if tracking enabled
        if rm_has_serial:
            for i in range(int(consumed_qty)):
                sn = f"{{supplied_item.rm_item_code}}-RM-{{frappe.generate_hash(length=8).upper()}}"
                frappe.get_doc({{
                    'doctype': 'Serial No',
                    'serial_no': sn,
                    'item_code': supplied_item.rm_item_code,
                    'warehouse': supplier_warehouse or fg_warehouse,
                    'company': company,
                    'status': 'Active',
                }}).insert(ignore_permissions=True)
        elif rm_has_batch:
            batch_name = f"{{supplied_item.rm_item_code}}-BATCH-{{frappe.generate_hash(length=6).upper()}}"
            frappe.get_doc({{
                'doctype': 'Batch',
                'batch_id': batch_name,
                'item': supplied_item.rm_item_code,
                'company': company,
                'manufacturing_date': date_val.isoformat(),
            }}).insert(ignore_permissions=True)

    if items:  # Only add record if there are items with pending qty
        records.append({{
            "supplier": sco_doc.supplier,
            "company": company,
            "posting_date": date_val.isoformat(),
            "posting_time": "10:00:00",
            "set_warehouse": fg_warehouse,
            "rejected_warehouse": rejected_warehouse or fg_warehouse,
            "supplier_warehouse": supplier_warehouse or fg_warehouse,
            "items": items,
            "supplied_items": supplied,
        }})

# Receipts against Subcontracting Inward Orders (sales-side)
for _ in range(max(0, volume - len(sco_names))):
    if not scio_names:
        break
    scio = rng.choice(scio_names)
    scio_doc = frappe.get_doc("Subcontracting Inward Order", scio)
    date_val = start + timedelta(days=rng.randint(0, span))

    items = []
    for item in scio_doc.items:
        qty = item.qty * rng.uniform(0.98, 1.02)
        items.append({{
            "item_code": item.item_code,
            "received_qty": round(qty, 2),
            "qty": item.qty,
            "warehouse": fg_warehouse,
        }})

    records.append({{
        "supplier": scio_doc.customer,
        "company": company,
        "posting_date": date_val.isoformat(),
        "posting_time": "10:00:00",
        "set_warehouse": fg_warehouse,
        "rejected_warehouse": rejected_warehouse or fg_warehouse,
        "items": items,
    }})

created = errors = 0
for r in records:
    try:
        scr = frappe.get_doc({{
            'doctype': 'Subcontracting Receipt',
            'supplier': r['supplier'],
            'company': company,
            'posting_date': r['posting_date'],
            'posting_time': r['posting_time'],
            'set_warehouse': r['set_warehouse'],
            'rejected_warehouse': r['rejected_warehouse'],
            'supplier_warehouse': r.get('supplier_warehouse', ''),
            'items': r['items'],
        }})

        if r.get('supplied_items'):
            for si in r['supplied_items']:
                scr.append('supplied_items', si)

        scr.insert(ignore_permissions=True)
        scr.submit()
        created += 1
    except Exception as e:
        print(f'WARN Subcontracting Receipt: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Subcontracting Receipts: created={{created}}, errors={{errors}}')
"""
        self._exec(script)