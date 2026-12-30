"""Food processing workstations with ERPNext v16 operating-cost components."""
from __future__ import annotations
import json
from demostackkit.seeder.base import BaseMasterSeeder

WORKSTATIONS=[
 ('Fruit & Vegetable Receiving','Weigh, sample and inspect incoming produce',500),
 ('Washing, Sorting & Preparation','Wash, sort, peel and prepare fresh produce',450),
 ('Pulping & Blending Line','Extract mango pulp and blend juice and ketchup recipes',650),
 ('Cooking & Pasteurisation Line','Cook ketchup and pasteurise beverage batches',800),
 ('Frying & Seasoning Line','Slice, fry and season potato chips',750),
 ('Filling & Sealing Line','Fill bottles and pouches, cap and seal packs',550),
 ('Metal Detection & Quality Lab','Inspect pH, Brix, moisture, net weight and packaging integrity',450),
 ('Carton Packing & Cold Dispatch','Case-pack, palletise and stage finished foods',350),
]
COMPONENTS=[('Labour',0.30),('Electricity',0.40),('Consumables',0.15),('Facility Rent',0.15)]

class WorkstationSeeder(BaseMasterSeeder):
    label='Food Production Workstations'
    priority=62
    def run(self):
        payload=json.dumps(WORKSTATIONS)
        components=json.dumps(COMPONENTS)
        script=f"""
import json
components=json.loads('''{components}''')
for component,share in components:
    if not frappe.db.exists('Workstation Operating Component',component):
        frappe.get_doc({{'doctype':'Workstation Operating Component','component_name':component}}).insert(ignore_permissions=True)
for name,desc,rate in json.loads('''{payload}'''):
    costs=[{{'operating_component':component,'operating_cost':round(rate*share,2)}} for component,share in components]
    if frappe.db.exists('Workstation',name):
        doc=frappe.get_doc('Workstation',name)
        doc.description=desc
        doc.workstation_costs=[]
        for row in costs:
            doc.append('workstation_costs',row)
        doc.save(ignore_permissions=True)
    else:
        doc=frappe.get_doc({{'doctype':'Workstation','workstation_name':name,'description':desc,'production_capacity':1}})
        for row in costs:
            doc.append('workstation_costs',row)
        doc.insert(ignore_permissions=True)
frappe.db.commit()
print('Food workstations and operating costs ready: '+str(len(json.loads('''{payload}'''))))
"""
        self._exec(script,timeout=180)
        self.ctx.cache_set('workstation_names',[r[0] for r in WORKSTATIONS])
