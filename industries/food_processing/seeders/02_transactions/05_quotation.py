"""Customer Quotations for selling finished goods."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

class QuotationSeeder(BaseTransactionSeeder):
    label = "Food Customer Quotations"
    priority = 220  # Selling flow
    _volume_attr = "quotations"
    default_volume = 15

    def validate(self) -> list[str]:
        errs = []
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
        items = self.ctx.cache_get("fg_item_codes", [])
        customers = self.ctx.cache_get("customer_names", [])

        if not items or not customers:
            return

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        # Equal distribution across all valid ERPNext Quotation statuses
        quotation_status_weights = {"draft": 0.25, "submitted": 0.25, "stopped": 0.25, "cancelled": 0.25}

        payload = json.dumps({
            "company": company,
            "currency": currency,
            "items": items,
            "customers": customers,
            "volume": self.volume,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "span": span,
            "status_weights": quotation_status_weights,
        })

        script = f"""
import json
from datetime import timedelta, date

payload = json.loads('''{payload}''')
company = payload['company']
currency = payload['currency']
items = payload['items']
customers = payload['customers']
volume = payload['volume']
start = date.fromisoformat(payload['start'])
end = date.fromisoformat(payload['end'])
span = payload['span']
default_status_weights = {{"draft": 0.25, "submitted": 0.25, "stopped": 0.25, "cancelled": 0.25}}
status_weights = payload.get('status_weights', default_status_weights)

import random as _random_module
rng = _random_module.Random({rng.randint(0, 2**32-1)})

# Get selling price list
price_list = frappe.db.get_value(
    "Price List", {{"selling": 1, "currency": currency}}, "name"
) or "Standard Selling"

records = []
for _ in range(volume):
    customer = rng.choice(customers)
    date_val = start + timedelta(days=rng.randint(0, span))
    valid_till = date_val + timedelta(days=rng.randint(14, 60))

    chosen = rng.sample(items, min(rng.randint(1, 3), len(items)))
    lines = []
    for item_code in chosen:
        valuation = frappe.db.get_value("Item", item_code, "valuation_rate") or 100
        rate = round(valuation * rng.uniform(1.3, 1.8), 2)
        lines.append({{
            "item_code": item_code,
            "qty": rng.randint(10, 200),
            "rate": rate,
            "uom": "Nos",
            "stock_uom": "Nos",
            "conversion_factor": 1,
        }})

    # Assign state: draft, submitted, stopped, or cancelled
    status = rng.choices(
        list(status_weights.keys()),
        weights=list(status_weights.values()),
        k=1,
    )[0]

    records.append({{
        "party_name": customer,
        "company": company,
        "currency": currency,
        "conversion_rate": 1.0,
        "selling_price_list": price_list,
        "transaction_date": date_val.isoformat(),
        "valid_till": valid_till.isoformat(),
        "items": lines,
        "status": status,
    }})

created = errors = 0
for r in records:
    try:
        q = frappe.get_doc({{
            'doctype': 'Quotation',
            'quotation_to': 'Customer',
            'party_name': r['party_name'],
            'company': company,
            'currency': r['currency'],
            'conversion_rate': r['conversion_rate'],
            'selling_price_list': r['selling_price_list'],
            'transaction_date': r['transaction_date'],
            'valid_till': r['valid_till'],
            'items': r['items'],
        }})
        status = r.get('status', 'submitted')
        if status == 'draft':
            # Keep as draft (docstatus = 0)
            q.insert(ignore_permissions=True)
        elif status == 'submitted':
            q.insert(ignore_permissions=True)
            q.submit()
        elif status == 'stopped':
            q.insert(ignore_permissions=True)
            q.submit()
            q.status = 'Stopped'
            q.save(ignore_permissions=True)
        elif status == 'cancelled':
            q.insert(ignore_permissions=True)
            q.submit()
            q.cancel()
        created += 1
    except Exception as e:
        print(f'WARN Quotation: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Quotations: created={{created}}, errors={{errors}}')
"""
        self._exec(script)