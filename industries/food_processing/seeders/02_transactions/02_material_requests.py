"""Material Requests for raw materials and packaging procurement."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

# State distribution: 30% completed (submitted), 30% in_progress (submitted), 40% new (draft)
_MR_STATUS_WEIGHTS = {"completed": 0.30, "in_progress": 0.30, "new": 0.40}

class MaterialRequestSeeder(BaseTransactionSeeder):
    label = "Food Material Requests"
    priority = 202  # Early in buying flow
    _volume_attr = "material_requests"
    default_volume = 12

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("rm_items"):
            errs.append("rm_items not in cache — run ItemSeeder first")
        if not self.ctx.cache_get("warehouse_names"):
            errs.append("warehouse_names not in cache — run WarehouseSeeder first")
        return errs

    def run(self) -> None:
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        abbr = self.ctx.cache_get("company_abbr", self.ctx.industry_config.company.abbr)
        items = self.ctx.cache_get("rm_items", [])

        if not items:
            return

        # Warehouses
        rm_warehouse = f"Raw Material Store - {abbr}"
        pkg_warehouse = f"Packaging Store - {abbr}"
        wip_warehouse = f"Work In Progress - {abbr}"

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        # Material request types
        mr_types = ["Purchase", "Material Transfer"]

        records = []
        for _ in range(self.volume):
            mr_type = rng.choice(mr_types)
            date_val = start + timedelta(days=rng.randint(0, span))
            schedule_date = date_val + timedelta(days=rng.randint(1, 7))

            # Choose items based on type
            if mr_type == "Purchase":
                chosen = rng.sample(items, min(rng.randint(2, 5), len(items)))
                warehouse = rm_warehouse
            else:
                # Transfer from RM to WIP for production
                chosen = rng.sample(items, min(rng.randint(1, 3), len(items)))
                warehouse = wip_warehouse

            lines = []
            for item in chosen:
                lines.append({
                    "item_code": item["item_code"],
                    "qty": rng.randint(50, 500),
                    "uom": item["stock_uom"],
                    "stock_uom": item["stock_uom"],
                    "warehouse": warehouse,
                    "schedule_date": schedule_date.isoformat(),
                })

            # Assign state: completed, in_progress, or new
            status = rng.choices(
                list(_MR_STATUS_WEIGHTS.keys()),
                weights=list(_MR_STATUS_WEIGHTS.values()),
                k=1,
            )[0]

            records.append({
                "material_request_type": mr_type,
                "company": company,
                "transaction_date": date_val.isoformat(),
                "schedule_date": schedule_date.isoformat(),
                "items": lines,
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
        mr = frappe.get_doc({{
            'doctype': 'Material Request',
            'company': company,
            'material_request_type': r['material_request_type'],
            'transaction_date': r['transaction_date'],
            'schedule_date': r['schedule_date'],
            'items': r['items'],
        }})
        status = r.get('status', 'completed')
        if status == 'new':
            # Keep as draft (docstatus = 0)
            mr.insert(ignore_permissions=True)
        else:
            # Submit for completed and in_progress
            mr.insert(ignore_permissions=True)
            mr.submit()
        created += 1
    except Exception as e:
        print(f'WARN Material Request: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Material Requests: created={{created}}, errors={{errors}}')
"""
        self._exec(script)