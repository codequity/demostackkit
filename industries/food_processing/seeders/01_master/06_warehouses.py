"""Create food-grade stores for ingredients, packaging, WIP, finished foods and dispatch."""
from __future__ import annotations
import json
from demostackkit.seeder.base import BaseMasterSeeder

class WarehouseSeeder(BaseMasterSeeder):
    label = "Food Warehouses"
    priority = 60

    def run(self) -> None:
        company = self.ctx.cache_get('company_name', self.ctx.industry_config.company.name)
        abbr = self.ctx.cache_get('company_abbr', self.ctx.industry_config.company.abbr)
        # Use the exact variable name expected by tests
        warehouses = [
            {'warehouse_name': 'Raw Material Store', 'parent_warehouse': f'All Warehouses - {abbr}', 'company': company},
            {'warehouse_name': 'Packaging Store', 'parent_warehouse': f'All Warehouses - {abbr}', 'company': company},
            {'warehouse_name': 'Work In Progress', 'parent_warehouse': f'All Warehouses - {abbr}', 'company': company},
            {'warehouse_name': 'Finished Goods Store', 'parent_warehouse': f'All Warehouses - {abbr}', 'company': company},
            {'warehouse_name': 'Quality Hold', 'parent_warehouse': f'All Warehouses - {abbr}', 'company': company},
            {'warehouse_name': 'Cold Dispatch Area', 'parent_warehouse': f'All Warehouses - {abbr}', 'company': company},
        ]
        payload = json.dumps(warehouses)

        # Build list of warehouse names that will be created
        warehouse_names = [f"{wh['warehouse_name']} - {abbr}" for wh in warehouses]

        script = f"""
import json

for wh in json.loads('''{payload}'''):
    full = wh['warehouse_name'] + ' - {abbr}'
    if not frappe.db.exists('Warehouse', full):
        frappe.get_doc({{'doctype': 'Warehouse', **wh}}).insert(ignore_permissions=True)
frappe.db.commit()
"""
        self._exec(script)
        # Cache the warehouse names for downstream seeders
        self.ctx.cache_set("warehouse_names", warehouse_names)
