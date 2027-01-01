"""Request for Quotation for procurement."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

# State distribution: 30% completed (submitted), 30% in_progress (submitted), 40% new (draft)
_RFQ_STATUS_WEIGHTS = {"completed": 0.30, "in_progress": 0.30, "new": 0.40}

class RequestForQuotationSeeder(BaseTransactionSeeder):
    label = "Food Requests for Quotation"
    priority = 203  # After Material Requests
    _volume_attr = "rfqs"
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
        items = self.ctx.cache_get("rm_items", [])
        suppliers = self.ctx.cache_get("supplier_names", [])

        if not items or not suppliers:
            return

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        # Build records with minimal info - warehouse will be resolved in the script
        records = []
        for _ in range(self.volume):
            date_val = start + timedelta(days=rng.randint(0, span))
            schedule_date = date_val + timedelta(days=rng.randint(7, 21))

            chosen = rng.sample(items, min(rng.randint(2, 4), len(items)))
            lines = []
            for item in chosen:
                lines.append({
                    "item_code": item["item_code"],
                    "qty": rng.randint(100, 1000),
                    "uom": item["stock_uom"],
                    "stock_uom": item["stock_uom"],
                    "conversion_factor": 1,
                })

            # Assign state: completed, in_progress, or new
            status = rng.choices(
                list(_RFQ_STATUS_WEIGHTS.keys()),
                weights=list(_RFQ_STATUS_WEIGHTS.values()),
                k=1,
            )[0]

            records.append({
                "company": company,
                "transaction_date": date_val.isoformat(),
                "schedule_date": schedule_date.isoformat(),
                "items": lines,
                "suppliers": rng.sample(suppliers, min(3, len(suppliers))),
                "status": status,
            })

        payload = json.dumps(records)
        script = f"""
import json

records = json.loads('''{payload}''')
company = '{company}'

created = errors = 0
for r in records:
    try:
        # Resolve warehouse for each item in the script
        for item in r['items']:
            item_warehouse = frappe.db.get_value(
                "Item Default", {{"parent": item["item_code"], "company": company}}, "default_warehouse"
            )
            if not item_warehouse:
                item_warehouse = frappe.db.get_value(
                    "Warehouse", {{"company": company, "is_group": 0}}, "name"
                )
            item["warehouse"] = item_warehouse

        rfq = frappe.get_doc({{
            'doctype': 'Request for Quotation',
            'company': company,
            'transaction_date': r['transaction_date'],
            'schedule_date': r['schedule_date'],
            'items': r['items'],
        }})

        # Add suppliers
        for sup in r['suppliers']:
            rfq.append('suppliers', {{'supplier': sup}})

        status = r.get('status', 'completed')
        if status == 'new':
            # Keep as draft (docstatus = 0)
            rfq.insert(ignore_permissions=True)
        else:
            # Submit for completed and in_progress
            rfq.insert(ignore_permissions=True)
            rfq.submit()
        created += 1
    except Exception as e:
        print(f'WARN Request for Quotation: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Requests for Quotation: created={{created}}, errors={{errors}}')
"""
        self._exec(script)