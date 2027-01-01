"""Supplier Quotations responding to RFQs."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

# Equal distribution across all valid ERPNext Supplier Quotation statuses.
#: Draft (docstatus=0), Submitted (docstatus=1), Stopped (docstatus=1 with stop flag), Cancelled (docstatus=2) — 0.25 each.
_SQ_STATUS_WEIGHTS = {"draft": 0.25, "submitted": 0.25, "stopped": 0.25, "cancelled": 0.25}

class SupplierQuotationSeeder(BaseTransactionSeeder):
    label = "Food Supplier Quotations"
    priority = 204  # After RFQs
    _volume_attr = "supplier_quotations"
    default_volume = 12

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("rm_items"):
            errs.append("rm_items not in cache — run ItemSeeder first")
        if not self.ctx.cache_get("supplier_names"):
            errs.append("supplier_names not in cache — run SupplierSeeder first")
        return errs

    def run(self) -> None:
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        currency = self.ctx.cache_get("currency", self.ctx.industry_config.company.currency)
        items = self.ctx.cache_get("rm_items", [])
        suppliers = self.ctx.cache_get("supplier_names", [])

        if not items or not suppliers:
            return

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        # Equal distribution across all valid ERPNext Supplier Quotation statuses
        sq_status_weights = {"draft": 0.25, "submitted": 0.25, "stopped": 0.25, "cancelled": 0.25}

        payload = json.dumps({
            "company": company,
            "currency": currency,
            "items": items,
            "suppliers": suppliers,
            "volume": self.volume,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "span": span,
        })
        status_weights_json = json.dumps(sq_status_weights)

        script = f"""
import json
from datetime import timedelta, date

payload = json.loads('''{payload}''')
company = payload['company']
currency = payload['currency']
items = payload['items']
suppliers = payload['suppliers']
volume = payload['volume']
start = date.fromisoformat(payload['start'])
end = date.fromisoformat(payload['end'])
span = payload['span']
status_weights = json.loads('''{status_weights_json}''')

import random as _random_module
rng = _random_module.Random({rng.randint(0, 2**32-1)})

# Get submitted RFQs to reference
rfq_names = frappe.cache().hget("food_rfq_names", "submitted") or []
if not rfq_names:
    rfq_names = frappe.get_all(
        "Request for Quotation",
        filters={{"docstatus": 1, "company": company}},
        pluck="name"
    )

records = []
for _ in range(volume):
    supplier = rng.choice(suppliers)
    date_val = start + timedelta(days=rng.randint(0, span))
    valid_till = date_val + timedelta(days=rng.randint(14, 30))

    chosen = rng.sample(items, min(rng.randint(2, 4), len(items)))
    lines = []
    for item in chosen:
        rate = round(item["valuation_rate"] * rng.uniform(0.95, 1.15), 2)
        lines.append({{
            "item_code": item["item_code"],
            "qty": rng.randint(100, 1000),
            "rate": rate,
            "uom": item["stock_uom"],
            "stock_uom": item["stock_uom"],
            "conversion_factor": 1,
        }})

    rfq_ref = rng.choice(rfq_names) if rfq_names else None

    # Assign state: draft, submitted, stopped, or cancelled
    sq_weights = status_weights
    status = rng.choices(
        list(sq_weights.keys()),
        weights=list(sq_weights.values()),
        k=1,
    )[0]

    records.append({{
        "supplier": supplier,
        "company": company,
        "currency": currency,
        "conversion_rate": 1.0,
        "transaction_date": date_val.isoformat(),
        "valid_till": valid_till.isoformat(),
        "items": lines,
        "rfq": rfq_ref,
        "status": status,
    }})

created = errors = 0
for r in records:
    try:
        sq = frappe.get_doc({{
            'doctype': 'Supplier Quotation',
            'supplier': r['supplier'],
            'company': company,
            'currency': r['currency'],
            'conversion_rate': r['conversion_rate'],
            'transaction_date': r['transaction_date'],
            'valid_till': r['valid_till'],
            'items': r['items'],
        }})

        if r.get('rfq'):
            sq.request_for_quotation = r['rfq']

        status = r.get('status', 'submitted')
        if status == 'draft':
            # Keep as draft (docstatus = 0)
            sq.insert(ignore_permissions=True)
        elif status == 'submitted':
            sq.insert(ignore_permissions=True)
            sq.submit()
        elif status == 'stopped':
            sq.insert(ignore_permissions=True)
            sq.submit()
            sq.status = 'Stopped'
            sq.save(ignore_permissions=True)
        elif status == 'cancelled':
            sq.insert(ignore_permissions=True)
            sq.submit()
            sq.cancel()
        created += 1
    except Exception as e:
        print(f'WARN Supplier Quotation: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Supplier Quotations: created={{created}}, errors={{errors}}')
"""
        self._exec(script)