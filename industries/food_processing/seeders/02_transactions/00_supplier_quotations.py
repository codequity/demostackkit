"""Create supplier responses against the generated food-processing RFQs."""
from __future__ import annotations

import json
from datetime import timedelta

from demostackkit.seeder.base import BaseTransactionSeeder


class SupplierQuotationSeeder(BaseTransactionSeeder):
    label = "Supplier Quotations"
    priority = 209
    _volume_attr = "purchase_orders"
    default_volume = 50

    def validate(self):
        if not self.ctx.cache_get("food_rfq_names"):
            return ["food_rfq_names not in cache — run Request for Quotation seeder first"]
        return []

    def run(self):
        rfq_names = self.ctx.cache_get("food_rfq_names", [])
        if not rfq_names:
            return
        payload = json.dumps(rfq_names)
        script = f"""
import json
import random
from datetime import timedelta
from frappe.utils import getdate

created = errors = 0
quotation_names = []
for rfq_name in json.loads('''{payload}'''):
    rfq = frappe.get_doc('Request for Quotation', rfq_name)
    for supplier_row in rfq.suppliers:
        try:
            items = []
            for requested in rfq.items:
                item = frappe.get_doc('Item', requested.item_code)
                base_rate = float(item.valuation_rate or item.standard_rate or 1)
                rate = round(base_rate * random.uniform(0.94, 1.16), 2)
                items.append({{
                    'item_code': requested.item_code,
                    'item_name': requested.item_name or item.item_name,
                    'description': requested.description or item.description,
                    'qty': requested.qty,
                    'uom': requested.uom or item.stock_uom,
                    'stock_uom': requested.stock_uom or item.stock_uom,
                    'conversion_factor': requested.conversion_factor or 1,
                    'rate': rate,
                    'lead_time_days': random.randint(3, 16),
                    'request_for_quotation': rfq.name,
                    'request_for_quotation_item': requested.name,
                    'warehouse': requested.warehouse,
                }})
            sq = frappe.get_doc({{
                'doctype': 'Supplier Quotation',
                'supplier': supplier_row.supplier,
                'company': rfq.company,
                'transaction_date': rfq.transaction_date,
                'valid_till': getdate(rfq.transaction_date) + timedelta(days=30),
                'items': items,
            }})
            sq.run_method('set_missing_values')
            sq.insert(ignore_permissions=True)
            sq.submit()
            quotation_names.append(sq.name)
            created += 1
        except Exception as exc:
            frappe.db.rollback()
            print(f"WARN Supplier Quotation for {{supplier_row.supplier}} / {{rfq.name}}: {{exc}}")
            errors += 1

frappe.db.commit()
print(f'Supplier Quotations: created={{created}}, errors={{errors}}')
print('DSK_FOOD_SUPPLIER_QUOTATIONS::' + json.dumps(quotation_names))
"""
        output = self._exec(script, timeout=300)
        for line in output.splitlines():
            if line.startswith("DSK_FOOD_SUPPLIER_QUOTATIONS::"):
                self.ctx.cache_set(
                    "food_supplier_quotation_names", json.loads(line.split("::", 1)[1])
                )
                break
