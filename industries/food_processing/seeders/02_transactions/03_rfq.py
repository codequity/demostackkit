"""Request for Quotation for procurement."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

# Equal distribution across all valid ERPNext Request for Quotation statuses.
#: Draft (docstatus=0), Submitted (docstatus=1), Stopped (docstatus=1 with stop flag), Cancelled (docstatus=2) — 0.25 each.
_RFQ_STATUS_WEIGHTS = {"draft": 0.25, "submitted": 0.25, "stopped": 0.25, "cancelled": 0.25}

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

            # Equal distribution across all valid ERPNext Request for Quotation statuses
        rfq_status_weights = {"draft": 0.25, "submitted": 0.25, "stopped": 0.25, "cancelled": 0.25}

        # Assign state: draft, submitted, stopped, or cancelled
        status = rng.choices(
            list(rfq_status_weights.keys()),
            weights=list(rfq_status_weights.values()),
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

        # Warehouses
        abbr = self.ctx.cache_get("company_abbr", self.ctx.industry_config.company.abbr)
        rm_warehouse = f"Raw Material Store - {abbr}"

        # Add warehouse to each item line in the records
        for r in records:
            for item in r['items']:
                item['warehouse'] = rm_warehouse

        payload = json.dumps({
            "company": company,
            "records": records,
        })
        script = f"""
import json

payload = json.loads('''{payload}''')
company = payload['company']
records = payload['records']

# Debug: print first record items
if records:
    print(f'DEBUG First record items: {{records[0][\"items\"]}}')

created = errors = 0
rfq_names = []
for r in records:
    try:
        rfq = frappe.get_doc({{
            'doctype': 'Request for Quotation',
            'company': company,
            'transaction_date': r['transaction_date'],
            'schedule_date': r['schedule_date'],
            'items': r['items'],
        }})

        # Add suppliers
        for sup in r['suppliers']:
            rfq.append('suppliers', {{'supplier': sup, 'send_email': 0}})

        status = r.get('status', 'submitted')
        if status == 'draft':
            # Keep as draft (docstatus = 0)
            rfq.insert(ignore_permissions=True)
        elif status == 'submitted':
            rfq.insert(ignore_permissions=True)
            rfq.submit()
        elif status == 'stopped':
            rfq.insert(ignore_permissions=True)
            rfq.submit()
            rfq.status = 'Stopped'
            rfq.save(ignore_permissions=True)
        elif status == 'cancelled':
            rfq.insert(ignore_permissions=True)
            rfq.submit()
            rfq.cancel()
        if status in ('submitted', 'stopped'):
            rfq_names.append(rfq.name)
        created += 1
    except Exception as e:
        print(f'WARN Request for Quotation: {{e}}')
        errors += 1

frappe.db.commit()
print('DSK_FOOD_RFQS::' + json.dumps(rfq_names))
# Cache the RFQ names for supplier quotations
submitted_rfqs = frappe.get_all("Request for Quotation", filters={{"docstatus": 1, "company": company}}, pluck="name")
if submitted_rfqs:
    frappe.cache().hset("food_rfq_names", "submitted", submitted_rfqs)
print(f'Requests for Quotation: created={{created}}, errors={{errors}}')
"""
        output = self._exec(script)
        for line in output.splitlines():
            if line.startswith("DSK_FOOD_RFQS::"):
                names = json.loads(line.split("::", 1)[1])
                if names:
                    self.ctx.cache_set("food_rfq_names", names)
                break