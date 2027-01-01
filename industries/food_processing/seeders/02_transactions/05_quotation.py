"""Customer Quotations for selling finished goods."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

# State distribution: 30% completed (submitted), 30% in_progress (submitted), 40% new (draft)
_QUOTATION_STATUS_WEIGHTS = {"completed": 0.30, "in_progress": 0.30, "new": 0.40}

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

        payload = json.dumps({
            "company": company,
            "currency": currency,
            "items": items,
            "customers": customers,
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
currency = payload['currency']
items = payload['items']
customers = payload['customers']
volume = payload['volume']
start = date.fromisoformat(payload['start'])
end = date.fromisoformat(payload['end'])
span = payload['span']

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

    # Assign state: completed, in_progress, or new
    status = rng.choices(
        ["completed", "in_progress", "new"],
        weights=[0.30, 0.30, 0.40],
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
        status = r.get('status', 'completed')
        if status == 'new':
            # Keep as draft (docstatus = 0)
            q.insert(ignore_permissions=True)
        else:
            # Submit for completed and in_progress
            q.insert(ignore_permissions=True)
            q.submit()
        created += 1
    except Exception as e:
        print(f'WARN Quotation: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Quotations: created={{created}}, errors={{errors}}')
"""
        self._exec(script)