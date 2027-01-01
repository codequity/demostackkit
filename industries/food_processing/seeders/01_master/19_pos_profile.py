"""POS Profile master data for FreshHarvest Foods retail operations."""
from __future__ import annotations
import json
from demostackkit.seeder.base import BaseMasterSeeder

class POSProfileSeeder(BaseMasterSeeder):
    label = "Food POS Profile"
    priority = 75  # after warehouses (60), company (10), items (30)

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("company_name"):
            errs.append("company_name not in cache")
        if not self.ctx.cache_get("fg_item_codes"):
            errs.append("fg_item_codes not in cache — run ItemSeeder first")
        return errs

    def run(self) -> None:
        cfg = self.ctx.industry_config
        company = self.ctx.cache_get("company_name", cfg.company.name)
        abbr = self.ctx.cache_get("company_abbr", cfg.company.abbr)
        currency = self.ctx.cache_get("currency", cfg.company.currency)

        # Get required warehouses
        fg_warehouse = f"Finished Goods Store - {abbr}"
        cost_center = self.ctx.cache_get("cost_center", f"Main - {abbr}")

        # Get income account
        income_account = self.ctx.cache_get("income_account")
        if not income_account:
            income_account = f"Sales - {abbr}"

        # Write-off account
        write_off_account = f"Cost of Goods Sold - {abbr}"

        # Cash and Bank accounts for payment modes
        # Use existing accounts from master data seeders
        cash_account = self.ctx.cache_get("cash_account", f"Cash - {abbr}")
        # Use Cash account for all payment modes since no Bank-type account exists yet
        # (Bank Overdraft Account - FHF has empty account_type and fails validation)
        bank_account = self.ctx.cache_get("bank_account", f"Cash - {abbr}")

        # Payment modes with accounts
        payment_modes = [
            {"mode_of_payment": "Cash", "default": 1, "account": cash_account},
            {"mode_of_payment": "Card", "default": 0, "account": bank_account},
            {"mode_of_payment": "UPI", "default": 0, "account": bank_account},
        ]

        payload = {
            "company": company,
            "currency": currency,
            "warehouse": fg_warehouse,
            "cost_center": cost_center,
            "income_account": income_account,
            "write_off_account": write_off_account,
            "write_off_cost_center": cost_center,
            "payment_modes": payment_modes,
            "cash_account": cash_account,
            "bank_account": bank_account,
        }
        payload_json = json.dumps(payload)

        script = f"""
import json

payload = json.loads('''{payload_json}''')
company = payload['company']
currency = payload['currency']

# Ensure payment modes exist with default accounts
for pm in payload['payment_modes']:
    mode = pm['mode_of_payment']
    if not frappe.db.exists('Mode of Payment', mode):
        doc = frappe.get_doc({{
            'doctype': 'Mode of Payment',
            'mode_of_payment': mode,
            'enabled': 1,
        }})
        if pm.get('default'):
            doc.default = 1
        # Add default account
        doc.append('accounts', {{'company': company, 'default_account': pm['account']}})
        doc.insert(ignore_permissions=True)
    else:
        # Update existing mode of payment with account if not set
        doc = frappe.get_doc('Mode of Payment', mode)
        existing = [a.default_account for a in doc.accounts if a.company == company]
        if not existing:
            doc.append('accounts', {{'company': company, 'default_account': pm['account']}})
            doc.save(ignore_permissions=True)

# Get price list - selling price lists don't have company filter
price_list = frappe.db.get_value('Price List', {{'selling': 1, 'currency': currency}}, 'name')
if not price_list:
    price_list = frappe.db.get_value('Price List', {{'currency': currency}}, 'name')
if not price_list:
    price_list = 'Standard Selling'

# Get sales taxes and charges template
tax_template = frappe.db.get_value(
    'Sales Taxes and Charges Template',
    {{'company': company}},
    'name'
)

# Get letter head - Letter Head doesn't have company field
letter_head = frappe.db.get_value('Letter Head', {{}}, 'name')

# Create or update POS Profile
pos_profile_name = 'FreshHarvest Retail'
if not frappe.db.exists('POS Profile', pos_profile_name):
    doc = frappe.get_doc({{
        'doctype': 'POS Profile',
        'name': pos_profile_name,
        'company': company,
        'warehouse': payload['warehouse'],
        'currency': currency,
        'selling_price_list': price_list,
        'cost_center': payload['cost_center'],
        'income_account': payload['income_account'],
        'write_off_account': payload['write_off_account'],
        'write_off_cost_center': payload['write_off_cost_center'],
        'write_off_limit': 100,
        'taxes_and_charges': tax_template or '',
        'letter_head': letter_head or '',
        'allow_partial_payment': 1,
        'validate_stock_on_save': 0,
        'update_stock': 1,
        'ignore_pricing_rule': 0,
        'print_receipt_on_order_complete': 1,
        'auto_add_item_to_cart': 0,
        'allow_rate_change': 1,
        'allow_discount_change': 1,
        'set_grand_total_to_default_mop': 1,
    }})

    # Add payment modes
    for pm in payload['payment_modes']:
        doc.append('payments', {{
            'mode_of_payment': pm['mode_of_payment'],
            'default': pm.get('default', 0),
        }})

    doc.insert(ignore_permissions=True)
    print(f'POS Profile created: {{pos_profile_name}}')
else:
    # Update existing profile with critical settings
    doc = frappe.get_doc('POS Profile', pos_profile_name)
    doc.validate_stock_on_save = 0
    doc.update_stock = 1
    doc.save(ignore_permissions=True)
    print(f'POS Profile updated: {{pos_profile_name}} (validate_stock_on_save=0, update_stock=1)')

# Cancel any existing open POS Opening Entries so we can change POS Settings invoice_type
eq = "="
open_entries = frappe.get_all(
    "POS Opening Entry",
    filters={{"docstatus": 1, "pos_closing_entry": [eq, ""]}},
    pluck="name"
)
for entry_name in open_entries:
    entry = frappe.get_doc("POS Opening Entry", entry_name)
    entry.cancel()
    print(f"Cancelled POS Opening Entry: {{entry_name}}")

# Set POS Settings invoice_type to POS Invoice mode so POS Invoices can be created
pos_settings = frappe.get_single("POS Settings")
pos_settings.invoice_type = "POS Invoice"
pos_settings.save(ignore_permissions=True)
frappe.db.commit()
"""
        self._exec(script)
        self.ctx.cache_set("pos_profile_name", "FreshHarvest Retail")