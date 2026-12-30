"""Create ingredient, packaging and finished-food items; populate shared seeder caches."""
from __future__ import annotations
import csv
import json
from demostackkit.seeder.base import BaseMasterSeeder

_FG = {"Mango Juice", "Tomato Ketchup", "Potato Chips"}
_RM = {"Fruits & Vegetables", "Ingredients & Additives", "Bottles & Closures", "Flexible Packaging"}

class ItemSeeder(BaseMasterSeeder):
    label = "Food Items (ingredients, packaging and finished goods)"
    priority = 30
    def validate(self):
        path = self.ctx.industry_config.industry_dir / self.ctx.industry_config.data.items
        return [] if path.exists() else [f"Items CSV not found: {path}"]
    def run(self):
        path = self.ctx.industry_config.industry_dir / self.ctx.industry_config.data.items
        with open(path, newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        payload = json.dumps(rows)
        uoms = json.dumps(sorted({row["stock_uom"] for row in rows if row.get("stock_uom")}))
        script = f"""
import json
for uom in json.loads('''{uoms}'''):
    if not frappe.db.exists('UOM', uom):
        frappe.get_doc({{'doctype': 'UOM', 'uom_name': uom}}).insert(ignore_permissions=True)
frappe.db.set_single_value('Stock Settings', 'enable_serial_and_batch_no_for_item', 1)
frappe.db.commit()
items = json.loads('''{payload}''')
created = updated = 0
for row in items:
    code=row['item_code']
    if frappe.db.exists('Item', code):
        doc=frappe.get_doc('Item', code)
        changed=False
        # Enrich only missing fields: do not overwrite user-maintained values.
        for field,value in (
            ('description', row.get('description') or (row['item_name']+' used in food processing.')),
            ('item_name', row.get('item_name')),
            ('item_group', row.get('item_group')),
            ('stock_uom', row.get('stock_uom')),
        ):
            if value and not doc.get(field):
                doc.set(field,value); changed=True
        if changed:
            doc.save(ignore_permissions=True); updated+=1
        continue
    doc = frappe.get_doc({{
        'doctype': 'Item',
        'item_code': code,
        'item_name': row['item_name'],
        'item_group': row['item_group'],
        'stock_uom': row['stock_uom'],
        'description': row.get('description') or (row['item_name']+' used in food processing.'),
        'is_stock_item': int(row.get('is_stock_item', 1)),
        'is_sales_item': int(row.get('is_sales_item', 0)),
        'is_purchase_item': int(row.get('is_purchase_item', 1)),
        'valuation_rate': float(row.get('valuation_rate') or 0),
        'standard_rate': float(row.get('selling_rate') or row.get('valuation_rate') or 0),
        'has_batch_no': int(row.get('has_batch_no', 0)),
        'has_expiry_date': int(row.get('has_expiry_date', 0)),
        'shelf_life_in_days': int(row.get('shelf_life_in_days') or (365 if int(row.get('has_expiry_date', 0)) else 0)),
    }})
    doc.insert(ignore_permissions=True); created+=1
frappe.db.commit()
print('Food Items: created='+str(created)+', enriched='+str(updated))
"""
        self._exec(script, timeout=180)
        self.ctx.cache_set("item_codes", [row["item_code"] for row in rows])
        self.ctx.cache_set("fg_item_codes", [row["item_code"] for row in rows if row["item_group"] in _FG])
        self.ctx.cache_set("rm_item_codes", [row["item_code"] for row in rows if row["item_group"] in _RM])
        self.ctx.cache_set("rm_items", [{"item_code":row["item_code"],"stock_uom":row["stock_uom"],"valuation_rate":float(row["valuation_rate"])} for row in rows if row["item_group"] in _RM])
        self.ctx.cache_set("item_valuation_by_code", {row["item_code"]:float(row["valuation_rate"]) for row in rows})
