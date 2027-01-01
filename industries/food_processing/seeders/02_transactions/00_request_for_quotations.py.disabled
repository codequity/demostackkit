"""Create ERPNext Request for Quotation documents for food-processing purchases."""
from __future__ import annotations

import json
from datetime import timedelta

from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date


class RequestForQuotationSeeder(BaseTransactionSeeder):
    label = "Requests for Quotation"
    priority = 208
    _volume_attr = "purchase_orders"
    default_volume = 50

    def validate(self):
        required = ("rm_supplier_names", "traded_supplier_names", "rm_items")
        return [
            f"{key} not in cache — run master seeders first"
            for key in required
            if not self.ctx.cache_get(key)
        ]

    def run(self):
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        suppliers = list(dict.fromkeys(
            self.ctx.cache_get("rm_supplier_names", [])
            + self.ctx.cache_get("traded_supplier_names", [])
        ))
        items = self.ctx.cache_get("rm_items", [])
        if not suppliers or not items:
            return

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max(1, (end - start).days)
        requests = []
        for _ in range(self.volume):
            transaction_date = start + timedelta(days=rng.randint(0, span))
            selected_suppliers = rng.sample(suppliers, min(rng.randint(2, 3), len(suppliers)))
            selected_items = rng.sample(items, min(rng.randint(1, 4), len(items)))
            lines = []
            for item in selected_items:
                lines.append({
                    "item_code": item["item_code"],
                    "qty": rng.randint(30, 400),
                    "uom": item["stock_uom"],
                    "stock_uom": item["stock_uom"],
                    "conversion_factor": 1,
                    "schedule_date": (transaction_date + timedelta(days=rng.randint(5, 18))).isoformat(),
                })
            requests.append({
                "company": company,
                "transaction_date": transaction_date.isoformat(),
                "schedule_date": max(line["schedule_date"] for line in lines),
                "suppliers": selected_suppliers,
                "items": lines,
            })

        payload = json.dumps(requests)
        script = f"""
import json

created = errors = 0
rfq_names = []
for data in json.loads('''{payload}'''):
    try:
        doc = frappe.get_doc({{
            'doctype': 'Request for Quotation',
            'company': data['company'],
            'transaction_date': data['transaction_date'],
            'schedule_date': data['schedule_date'],
            'subject': 'Food ingredients and packaging quotation request',
            'message_for_supplier': 'Please provide your best commercial offer and delivery commitment.',
            'suppliers': [
                {{'supplier': supplier, 'send_email': 0}}
                for supplier in data['suppliers']
            ],
            'items': data['items'],
        }})
        doc.insert(ignore_permissions=True)
        doc.submit()
        rfq_names.append(doc.name)
        created += 1
    except Exception as exc:
        frappe.db.rollback()
        print(f"WARN Request for Quotation: {{exc}}")
        errors += 1

frappe.db.commit()
print(f'Requests for Quotation: created={{created}}, errors={{errors}}')
print('DSK_FOOD_RFQS::' + json.dumps(rfq_names))
"""
        output = self._exec(script, timeout=300)
        for line in output.splitlines():
            if line.startswith("DSK_FOOD_RFQS::"):
                self.ctx.cache_set("food_rfq_names", json.loads(line.split("::", 1)[1]))
                break
