"""Pricing Rules for volume discounts and customer-specific pricing."""
from __future__ import annotations
import json
from demostackkit.seeder.base import BaseMasterSeeder

class PricingRuleSeeder(BaseMasterSeeder):
    label = "Food Pricing Rules"
    priority = 76  # After POS Profile
    _volume_attr = "pricing_rules"
    default_volume = 5

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("fg_item_codes"):
            errs.append("fg_item_codes not in cache — run ItemSeeder first")
        if not self.ctx.cache_get("customer_names"):
            errs.append("customer_names not in cache — run CustomerSeeder first")
        return errs

    def run(self) -> None:
        cfg = self.ctx.industry_config
        company = self.ctx.cache_get("company_name", cfg.company.name)
        currency = self.ctx.cache_get("currency", cfg.company.currency)
        items = self.ctx.cache_get("fg_item_codes", [])
        customers = self.ctx.cache_get("customer_names", [])

        if not items or not customers:
            return

        # Build the payload with all dynamic values needed
        selling_price_list = "Standard Selling"
        buying_price_list = "Standard Buying"
        customer_groups = []
        rm_suppliers = self.ctx.cache_get("rm_supplier_names", [])

        # Get price list info from cache if available, otherwise use defaults
        # We'll use the script to query at runtime

        payload = json.dumps({
            "company": company,
            "currency": currency,
            "items": items,
            "customers": customers,
            "rm_suppliers": rm_suppliers,
            "volume": getattr(cfg.seed.volumes, "pricing_rules", 5),
        })

        script = f"""
import json

payload = json.loads('''{payload}''')
company = payload['company']
currency = payload['currency']
items = payload['items']
customers = payload['customers']
rm_suppliers = payload['rm_suppliers']
volume = payload['volume']

# Get selling price list
selling_price_list = frappe.db.get_value(
    "Price List", {{"selling": 1, "currency": currency}}, "name"
) or "Standard Selling"

# Get buying price list
buying_price_list = frappe.db.get_value(
    "Price List", {{"buying": 1, "currency": currency}}, "name"
) or "Standard Buying"

# Get customer groups
customer_groups = frappe.get_all("Customer Group", pluck="name")

rules = []

# Volume discount rule for all customers (applies_on Transaction)
rules.append({{
    "title": "Volume Discount - All Products",
    "apply_on": "Transaction",
    "price_or_product_discount": "Price",
    "rate_or_discount": "Discount Percentage",
    "discount_percentage": 5,
    "min_qty": 100,
    "valid_from": "2024-01-01",
    "company": company,
    "currency": currency,
    "selling": 1,
    "buying": 0,
    "for_price_list": selling_price_list,
}})

# Customer group discount — uses applicable_for instead of apply_on="Customer Group"
if "Retail Chains" in customer_groups:
    rules.append({{
        "title": "Retail Chain Discount",
        "apply_on": "Transaction",
        "applicable_for": "Customer Group",
        "customer_group": "Retail Chains",
        "price_or_product_discount": "Price",
        "rate_or_discount": "Discount Percentage",
        "discount_percentage": 8,
        "valid_from": "2024-01-01",
        "company": company,
        "currency": currency,
        "selling": 1,
        "buying": 0,
        "for_price_list": selling_price_list,
    }})

if "Hotels & Restaurants" in customer_groups:
    rules.append({{
        "title": "Hospitality Discount",
        "apply_on": "Transaction",
        "applicable_for": "Customer Group",
        "customer_group": "Hotels & Restaurants",
        "price_or_product_discount": "Price",
        "rate_or_discount": "Discount Percentage",
        "discount_percentage": 10,
        "valid_from": "2024-01-01",
        "company": company,
        "currency": currency,
        "selling": 1,
        "buying": 0,
        "for_price_list": selling_price_list,
    }})

# Specific item promotion
if items:
    item = items[0]
    valuation = frappe.db.get_value("Item", item, "valuation_rate") or 100
    rules.append({{
        "title": f"Promo - {{item}}",
        "apply_on": "Item Code",
        "item_code": item,
        "price_or_product_discount": "Price",
        "rate_or_discount": "Rate",
        "rate": round(valuation * 1.4, 2),
        "valid_from": "2024-01-01",
        "valid_upto": "2024-12-31",
        "company": company,
        "currency": currency,
        "selling": 1,
        "buying": 0,
        "for_price_list": selling_price_list,
    }})

# Buying price rule for raw materials — applies_on Transaction with applicable_for Supplier
if buying_price_list and rm_suppliers:
    rules.append({{
        "title": "Raw Material Preferred Supplier Pricing",
        "apply_on": "Transaction",
        "applicable_for": "Supplier",
        "supplier": rm_suppliers[0],
        "price_or_product_discount": "Price",
        "rate_or_discount": "Discount Percentage",
        "discount_percentage": 3,
        "valid_from": "2024-01-01",
        "company": company,
        "currency": currency,
        "selling": 0,
        "buying": 1,
        "for_price_list": buying_price_list,
    }})

# Filter valid rules
valid_rules = []
for r in rules:
    if r.get("supplier") or r.get("customer_group") or r.get("item_code") or r.get("min_qty"):
        valid_rules.append(r)

created = skipped = errors = 0
for r in valid_rules:
    try:
        if frappe.db.exists('Pricing Rule', r['title']):
            skipped += 1
            continue
        
        doc = frappe.get_doc({{
            'doctype': 'Pricing Rule',
            'title': r['title'],
            'apply_on': r['apply_on'],
            'price_or_product_discount': r['price_or_product_discount'],
            'rate_or_discount': r['rate_or_discount'],
            'company': company,
            'currency': r['currency'],
            'selling': r.get('selling', 0),
            'buying': r.get('buying', 0),
            'for_price_list': r['for_price_list'],
            'valid_from': r['valid_from'],
            'valid_upto': r.get('valid_upto'),
        }})
        
        if r.get('rate_or_discount') == 'Discount Percentage':
            doc.discount_percentage = r['discount_percentage']
            if r.get('min_qty'):
                doc.min_qty = r['min_qty']
        elif r.get('rate_or_discount') == 'Rate':
            doc.rate = r['rate']
        
        if r.get('item_code'):
            doc.append('items', {{'item_code': r['item_code']}})
        if r.get('customer_group'):
            doc.customer_group = r['customer_group']
            doc.applicable_for = 'Customer Group'
        if r.get('supplier'):
            doc.supplier = r['supplier']
            doc.applicable_for = 'Supplier'
        
        doc.insert(ignore_permissions=True)
        created += 1
    except Exception as e:
        print(f'WARN Pricing Rule {{r["title"]}}: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Pricing Rules: created={{created}}, skipped={{skipped}}, errors={{errors}}')
"""
        self._exec(script)
