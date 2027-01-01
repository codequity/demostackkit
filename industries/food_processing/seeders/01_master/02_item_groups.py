"""Food processing item group hierarchy."""
from __future__ import annotations

import json

from demostackkit.seeder.base import BaseMasterSeeder

_ITEM_GROUPS = [
    {"item_group_name": "Raw Materials", "parent_item_group": "All Item Groups", "is_group": 1},
    {"item_group_name": "Packaging Materials", "parent_item_group": "All Item Groups", "is_group": 1},
    {"item_group_name": "Finished Foods", "parent_item_group": "All Item Groups", "is_group": 1},
    {"item_group_name": "Fruits & Vegetables", "parent_item_group": "Raw Materials"},
    {"item_group_name": "Ingredients & Additives", "parent_item_group": "Raw Materials"},
    {"item_group_name": "Bottles & Closures", "parent_item_group": "Packaging Materials"},
    {"item_group_name": "Flexible Packaging", "parent_item_group": "Packaging Materials"},
    {"item_group_name": "Mango Juice", "parent_item_group": "Finished Foods"},
    {"item_group_name": "Tomato Ketchup", "parent_item_group": "Finished Foods"},
    {"item_group_name": "Potato Chips", "parent_item_group": "Finished Foods"},
]

class ItemGroupSeeder(BaseMasterSeeder):
    label = "Food Item Groups"
    priority = 20

    def run(self) -> None:
        # Convert to (name, parent) tuples for the generated script's iteration
        payload = json.dumps([(g["item_group_name"], g["parent_item_group"]) for g in _ITEM_GROUPS])
        script = f"""
import json

if not frappe.db.exists("Item Group", "All Item Groups"):
    frappe.get_doc({{"doctype": "Item Group", "item_group_name": "All Item Groups", "is_group": 1}}).insert(ignore_permissions=True)

# Parent nodes must be group nodes before child groups are inserted.
parent_names = ["Raw Materials", "Packaging Materials", "Finished Foods"]
for name in parent_names:
    if frappe.db.exists("Item Group", name):
        frappe.db.set_value("Item Group", name, "is_group", 1, update_modified=False)
        frappe.db.set_value("Item Group", name, "parent_item_group", "All Item Groups", update_modified=False)
    else:
        frappe.get_doc({{"doctype": "Item Group", "item_group_name": name, "parent_item_group": "All Item Groups", "is_group": 1}}).insert(ignore_permissions=True)

for name, parent in json.loads('''{payload}'''):
    if name in parent_names:
        continue
    if not frappe.db.exists("Item Group", name):
        frappe.get_doc({{"doctype": "Item Group", "item_group_name": name, "parent_item_group": parent, "is_group": 0}}).insert(ignore_permissions=True)

frappe.db.commit()
"""
        self._exec(script)