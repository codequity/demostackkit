"""Landed Cost Vouchers for food processing procurement.

Landed Cost Voucher adds freight, duty and other charges to the cost of received items.
Requires submitted Purchase Receipts or Purchase Invoices to link against.
"""
from __future__ import annotations
import json
from datetime import timedelta, date
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

# Equal distribution across all valid ERPNext Landed Cost Voucher statuses
# (docstatus: 0=Draft, 1=Submitted, 2=Cancelled)
_LCV_STATUS_WEIGHTS = {"draft": 0.25, "submitted": 0.5, "cancelled": 0.25}


class LandedCostVoucherSeeder(BaseTransactionSeeder):
    label = "Food Landed Cost Vouchers"
    priority = 215  # After purchase receipts/invoices
    _volume_attr = "landed_cost_vouchers"
    default_volume = 10

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("purchase_receipts"):
            errs.append("purchase_receipts not in cache — run PurchaseReceiptSeeder first")
        if not self.ctx.cache_get("purchase_invoice_names"):
            errs.append("purchase_invoice_names not in cache — run PurchaseInvoiceSeeder first")
        return errs

    def run(self) -> None:
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        abbr = self.ctx.cache_get("company_abbr", self.ctx.industry_config.company.abbr)
        purchase_receipts = self.ctx.cache_get("purchase_receipts", [])
        purchase_invoices = self.ctx.cache_get("purchase_invoice_names", [])
        currency = self.ctx.cache_get("currency", self.ctx.industry_config.company.currency)

        if not (purchase_receipts or purchase_invoices):
            return

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        # Common landed cost expense types for food processing
        expense_types = [
            {"description": "Freight & Transportation", "pct_of_total": 0.35},
            {"description": "Customs Duty", "pct_of_total": 0.25},
            {"description": "Insurance", "pct_of_total": 0.15},
            {"description": "Clearing & Forwarding Charges", "pct_of_total": 0.10},
            {"description": "Port Handling Charges", "pct_of_total": 0.10},
            {"description": "Quality Inspection Fees", "pct_of_total": 0.05},
        ]

        status_weights = {"draft": 0.25, "submitted": 0.5, "cancelled": 0.25}

        payload = json.dumps({
            "company": company,
            "abbr": abbr,
            "currency": currency,
            "purchase_receipts": purchase_receipts,
            "purchase_invoices": purchase_invoices,
            "expense_types": expense_types,
            "volume": self.volume,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "span": span,
            "status_weights": status_weights,
            "rng_seed": rng.randint(0, 2**32 - 1),
        })

        script = f"""
import json
from datetime import timedelta, date
import random as _random_module

payload = json.loads('''{payload}''')
company = payload['company']
abbr = payload['abbr']
currency = payload['currency']
purchase_receipts = payload['purchase_receipts']
purchase_invoices = payload['purchase_invoices']
expense_types = payload['expense_types']
volume = payload['volume']
start = date.fromisoformat(payload['start'])
end = date.fromisoformat(payload['end'])
span = payload['span']
status_weights = payload.get('status_weights', {{"draft": 0.25, "submitted": 0.5, "cancelled": 0.25}})
rng = _random_module.Random(payload['rng_seed'])

# Get expense accounts suitable for landed costs (freight, transport, customs, etc.)
# Query for accounts with relevant types or names
expense_accounts = frappe.get_all(
    'Account',
    filters={{
        'company': company,
        'is_group': 0,
        'account_type': ['in', ['Cost of Goods Sold', 'Direct Expense', 'Indirect Expense', 'Chargeable', 'Expense Account']],
    }},
    fields=['name', 'account_name', 'account_type'],
)

# Also include accounts with names containing freight/transport/duty/insurance/etc keywords
freight_keywords = ['freight', 'transport', 'carriage', 'landing', 'import', 'custom', 'duty', 'clearing', 'forwarding', 'insurance', 'handling', 'logistics', 'forwarding', 'charges']
additional_accounts = frappe.get_all(
    'Account',
    filters={{
        'company': company,
        'is_group': 0,
        'account_name': ['like', '%Freight%'],
    }},
    fields=['name', 'account_name', 'account_type'],
)

# Combine and deduplicate
all_expense_accounts = {{a.name: a for a in expense_accounts}}
for a in additional_accounts:
    all_expense_accounts[a.name] = a

# Also check for other keywords in account_name
for kw in freight_keywords[1:]:  # Skip 'freight' since already checked
    kw_title = kw.title()
    more = frappe.get_all(
        'Account',
        filters={{
            'company': company,
            'is_group': 0,
            'account_name': ['like', f'%{{kw_title}}%'],
        }},
        fields=['name', 'account_name', 'account_type'],
    )
    for a in more:
        all_expense_accounts[a.name] = a

expense_accounts = [a.name for a in all_expense_accounts.values()]

# Get submitted purchase receipts with their items
pr_items = []
for pr_name in purchase_receipts:
    try:
        pr = frappe.get_doc("Purchase Receipt", pr_name)
        if pr.docstatus == 1:
            for item in pr.items:
                pr_items.append({{
                    "receipt_document_type": "Purchase Receipt",
                    "receipt_document": pr_name,
                    "supplier": pr.supplier,
                    "posting_date": pr.posting_date,
                    "grand_total": pr.grand_total,
                    "item_code": item.item_code,
                    "item_name": item.item_name,
                    "qty": item.qty,
                    "rate": item.rate,
                    "amount": item.amount,
                    "purchase_receipt_item": item.name,
                    "cost_center": item.cost_center or f"Main - {{abbr}}",
                }})
    except Exception as e:
        print(f'WARN LCV: could not load PR {{pr_name}}: {{e}}')

# Get submitted purchase invoices with their items
pi_items = []
for pi_name in purchase_invoices:
    try:
        pi = frappe.get_doc("Purchase Invoice", pi_name)
        if pi.docstatus == 1:
            for item in pi.items:
                pi_items.append({{
                    "receipt_document_type": "Purchase Invoice",
                    "receipt_document": pi_name,
                    "supplier": pi.supplier,
                    "posting_date": pi.posting_date,
                    "grand_total": pi.grand_total,
                    "item_code": item.item_code,
                    "item_name": item.item_name,
                    "qty": item.qty,
                    "rate": item.rate,
                    "amount": item.amount,
                    "purchase_receipt_item": item.name,
                    "cost_center": item.cost_center or f"Main - {{abbr}}",
                }})
    except Exception as e:
        print(f'WARN LCV: could not load PI {{pi_name}}: {{e}}')

all_receipt_items = pr_items + pi_items
if not all_receipt_items:
    print('Landed Cost Vouchers: no submitted purchase receipts or invoices with items found')
    raise SystemExit(0)

# Filter expense accounts for freight/transport type
freight_accounts = [a for a in expense_accounts if any(kw in a.lower() for kw in ['freight', 'transport', 'carriage', 'landing', 'import', 'custom', 'duty', 'clearing', 'forwarding', 'insurance', 'handling', 'logistics'])]
if not freight_accounts:
    freight_accounts = expense_accounts

records = []
for _ in range(min(volume, max(1, len(all_receipt_items) // 2 + 1))):
    # Pick 2-5 receipt items for this LCV (or fewer if not enough items)
    max_items = min(5, len(all_receipt_items))
    if max_items < 2:
        # Not enough items for a proper LCV, skip
        continue
    num_items = rng.randint(2, max_items)
    selected_items = rng.sample(all_receipt_items, num_items)

    # Group by receipt document
    receipt_docs = {{}}
    for item in selected_items:
        key = (item['receipt_document_type'], item['receipt_document'])
        if key not in receipt_docs:
            receipt_docs[key] = {{
                "receipt_document_type": item['receipt_document_type'],
                "receipt_document": item['receipt_document'],
                "supplier": item['supplier'],
                "posting_date": item['posting_date'],
                "grand_total": item['grand_total'],
            }}

    # Posting date: within a week after the latest receipt
    latest_receipt_date = max(r['posting_date'] for r in receipt_docs.values())
    if isinstance(latest_receipt_date, str):
        latest_receipt_date = date.fromisoformat(latest_receipt_date)
    posting_date = latest_receipt_date + timedelta(days=rng.randint(0, 7))

    # Calculate total item amount
    total_item_amount = sum(item['amount'] for item in selected_items)

    # Create tax/charge entries (landed costs)
    taxes = []
    total_landed_cost = 0
    for exp_type in expense_types:
        if rng.random() < 0.7:  # 70% chance to include each expense type
            amount = total_item_amount * exp_type['pct_of_total'] * rng.uniform(0.8, 1.2)
            expense_account = rng.choice(freight_accounts)
            taxes.append({{
                "description": exp_type['description'],
                "amount": round(amount, 2),
                "expense_account": expense_account,
                "cost_center": f"Main - {{abbr}}",
            }})
            total_landed_cost += amount

    if not taxes:
        continue

    # Assign state
    status = rng.choices(
        list(status_weights.keys()),
        weights=list(status_weights.values()),
        k=1,
    )[0]

    # Build items table
    lcv_items = []
    for item in selected_items:
        lcv_items.append({{
            "item_code": item['item_code'],
            "description": item['item_name'],
            "receipt_document_type": item['receipt_document_type'],
            "receipt_document": item['receipt_document'],
            "qty": item['qty'],
            "rate": item['rate'],
            "amount": item['amount'],
            "purchase_receipt_item": item['purchase_receipt_item'],
            "cost_center": item['cost_center'],
        }})

    records.append({{
        "company": company,
        "posting_date": posting_date.isoformat(),
        "purchase_receipts": list(receipt_docs.values()),
        "items": lcv_items,
        "taxes": taxes,
        "total_taxes_and_charges": round(total_landed_cost, 2),
        "distribute_charges_based_on": rng.choice(["Qty", "Amount"]),
        "status": status,
    }})

created = errors = 0
for r in records:
    try:
        lcv = frappe.get_doc({{
            'doctype': 'Landed Cost Voucher',
            'company': r['company'],
            'posting_date': r['posting_date'],
            'purchase_receipts': r['purchase_receipts'],
            'items': r['items'],
            'taxes': r['taxes'],
            'distribute_charges_based_on': r['distribute_charges_based_on'],
        }})

        if r['status'] == 'draft':
            lcv.insert(ignore_permissions=True)
        elif r['status'] == 'submitted':
            lcv.insert(ignore_permissions=True)
            lcv.submit()
        elif r['status'] == 'cancelled':
            lcv.insert(ignore_permissions=True)
            lcv.submit()
            lcv.cancel()

        created += 1
    except Exception as e:
        print(f'WARN Landed Cost Voucher: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Landed Cost Vouchers: created={{created}}, errors={{errors}}')
"""
        self._exec(script)