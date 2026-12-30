"""Create Purchase Orders from the lowest valid Supplier Quotation per RFQ."""
from __future__ import annotations

import json

from demostackkit.seeder.base import BaseTransactionSeeder


class PurchaseOrderSeeder(BaseTransactionSeeder):
    label = "Food Ingredient & Packaging Purchase Orders"
    priority = 210
    _volume_attr = "purchase_orders"
    default_volume = 50

    def validate(self):
        return [
            "food_supplier_quotation_names not in cache — run Supplier Quotation seeder first"
        ] if not self.ctx.cache_get("food_supplier_quotation_names") else []

    def run(self):
        quotation_names = self.ctx.cache_get("food_supplier_quotation_names", [])
        if not quotation_names:
            return
        payload = json.dumps(quotation_names)
        script = f"""
import json
from erpnext.buying.doctype.supplier_quotation.supplier_quotation import make_purchase_order

created = skipped = errors = 0
processed_rfqs = set()
for quotation_name in json.loads('''{payload}'''):
    try:
        quotation = frappe.get_doc('Supplier Quotation', quotation_name)
        if quotation.docstatus != 1 or quotation.status in ('Expired', 'Cancelled', 'Stopped'):
            skipped += 1
            continue
        rfq_names = {{
            row.request_for_quotation
            for row in quotation.items
            if row.request_for_quotation
        }}
        if not rfq_names or any(name in processed_rfqs for name in rfq_names):
            skipped += 1
            continue

        # Select the lowest valid submitted supplier quotation for this RFQ.
        competitors = frappe.get_all(
            'Supplier Quotation Item',
            filters={{'request_for_quotation': ['in', list(rfq_names)], 'docstatus': 1}},
            fields=['parent'],
            distinct=True,
        )
        candidates = []
        for row in competitors:
            candidate = frappe.get_doc('Supplier Quotation', row.parent)
            if candidate.docstatus == 1 and candidate.status not in ('Expired', 'Cancelled', 'Stopped'):
                candidates.append(candidate)
        if not candidates:
            skipped += 1
            continue
        winner = min(candidates, key=lambda doc: float(doc.grand_total or doc.total or 0))
        if winner.name != quotation.name:
            skipped += 1
            continue

        po = make_purchase_order(winner.name)
        if not po.items:
            skipped += 1
            continue
        po.insert(ignore_permissions=True)
        po.submit()
        processed_rfqs.update(rfq_names)
        created += 1
    except Exception as exc:
        frappe.db.rollback()
        print(f"WARN Purchase Order from Supplier Quotation {{quotation_name}}: {{exc}}")
        errors += 1

frappe.db.commit()
print(f'Food Purchase Orders from Supplier Quotations: created={{created}}, skipped={{skipped}}, errors={{errors}}')
"""
        self._exec(script, timeout=300)
