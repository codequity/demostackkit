"""Subcontracting BOMs for outsourced processing steps."""
from __future__ import annotations
import json
from demostackkit.seeder.base import BaseMasterSeeder

class SubcontractingBOMSeeder(BaseMasterSeeder):
    label = "Food Subcontracting BOMs"
    priority = 72  # After Subcontracting Setup (71)
    default_volume = 2

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("subcontract_setup"):
            errs.append("subcontract_setup not in cache — run SubcontractingSetupSeeder first")
        return errs

    def run(self) -> None:
        cfg = self.ctx.industry_config
        company = self.ctx.cache_get("company_name", cfg.company.name)
        setup = self.ctx.cache_get("subcontract_setup", {})

        if not setup.get("item_codes"):
            return

        # Use volume from config
        volume = getattr(cfg.seed.volumes, "subcontracting_boms", 2)
        item_codes = setup["item_codes"][:volume]
        
        payload = json.dumps({
            "company": company,
            "item_codes": item_codes,
            "service_items": setup["service_items"],
            "item_details": setup["item_details"],
        })

        script = f"""
import json

payload = json.loads('''{payload}''')
company = payload['company']
item_codes = payload['item_codes']
service_items = payload['service_items']
item_details = payload['item_details']

created = skipped = errors = 0
for item_code in item_codes:
    try:
        # Get the BOM for this item
        bom_name = frappe.db.get_value(
            "BOM", {{"item": item_code, "is_active": 1, "is_default": 1, "docstatus": 1}},
            "name"
        )
        
        service_item = service_items.get(item_code)
        if not bom_name or not service_item:
            continue
        
        # Get BOM details
        bom = frappe.get_doc("BOM", bom_name)
        
        if frappe.db.exists('Subcontracting BOM', {{'finished_good': item_code, 'service_item': service_item, 'docstatus': 1}}):
            skipped += 1
            continue
        
        doc = frappe.get_doc({{
            'doctype': 'Subcontracting BOM',
            'finished_good': item_code,
            'finished_good_qty': bom.quantity,
            'finished_good_uom': frappe.db.get_value("Item", item_code, "stock_uom"),
            'finished_good_bom': bom_name,
            'service_item': service_item,
            'service_item_qty': 1,
            'service_item_uom': item_details[item_code]["stock_uom"],
            'is_active': 1,
        }})
        doc.insert(ignore_permissions=True)
        doc.submit()
        created += 1
    except Exception as e:
        print(f'WARN Subcontracting BOM {{item_code}}: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Subcontracting BOMs: created={{created}}, skipped={{skipped}}, errors={{errors}}')
"""
        self._exec(script)
