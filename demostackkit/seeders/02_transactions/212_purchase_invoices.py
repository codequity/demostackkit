"""
Shared seeder: Purchase Invoices against every Purchase Receipt created by
`211_purchase_receipts.py` (ref #35).

One invoice per receipt via ERPNext's own
`purchase_receipt.make_purchase_invoice()` mapper — no separate volume knob,
since it just closes out whatever `211_purchase_receipts.py` already decided
to receive.

Priority 212 — right after Purchase Receipts (211), ahead of Return to Vendor
(213) so the normal, non-rejected receipts are fully invoiced before the
rejected ones get their return documents.
"""

from __future__ import annotations

import json

from demostackkit.seeder.base import BaseTransactionSeeder

#: Status mix across Purchase Invoices. Must sum to 1.
#: "completed" -> Docstatus 1 (Submitted), "in_progress" -> Docstatus 0 (Draft),
#: "new" -> Docstatus 0 (Draft, not yet processed)
_PI_STATUS_WEIGHTS: dict[str, float] = {
    "completed": 0.30,
    "in_progress": 0.30,
    "new": 0.40,
}


class PurchaseInvoiceSeeder(BaseTransactionSeeder):
    label = "Purchase Invoices"
    priority = 212

    def run(self) -> None:
        receipt_names = self.ctx.cache_get("purchase_receipts", [])
        if not receipt_names:
            return

        payload = {
            "receipt_names": receipt_names,
            "status_weights": _PI_STATUS_WEIGHTS,
        }
        payload_json = json.dumps(payload)
        script = f"""
import json
import random as _random_mod

from erpnext.stock.doctype.purchase_receipt.purchase_receipt import make_purchase_invoice

payload = json.loads('''{payload_json}''')
receipt_names = payload['receipt_names']
status_weights = payload['status_weights']
rng = _random_mod.Random(42)  # deterministic per run

created = errors = 0
for pr_name in receipt_names:
    try:
        pi = make_purchase_invoice(pr_name)

        # Pick status for this invoice
        status = rng.choices(
            list(status_weights.keys()),
            weights=list(status_weights.values()),
            k=1,
        )[0]

        pi.insert(ignore_permissions=True)
        if status == "completed":
            pi.submit()
        # "in_progress" and "new" stay as Draft (docstatus=0)
        created += 1
    except Exception as e:
        print(f'WARN Purchase Invoice for {{pr_name}}: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Purchase Invoices: created={{created}}, errors={{errors}}')
"""
        self._exec(script, timeout=300)
