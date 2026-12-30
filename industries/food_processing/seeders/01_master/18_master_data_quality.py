"""Audit only the food-processing records and report incomplete business data."""
from __future__ import annotations
import csv
from demostackkit.seeder.base import BaseMasterSeeder

class FoodMasterDataQualitySeeder(BaseMasterSeeder):
    label="Food Master Data Completeness Audit"
    priority=90
    def run(self):
        cfg=self.ctx.industry_config
        company=cfg.company.name
        with (cfg.industry_dir / cfg.data.items).open(newline="",encoding="utf-8") as f:
            item_codes=[r["item_code"] for r in csv.DictReader(f)]
        asset_categories=["Food Processing Equipment","Packaging Line Equipment","Quality Laboratory Equipment","Cold Chain & Material Handling"]
        workstation_names=[
            "Fruit & Vegetable Receiving","Washing, Sorting & Preparation",
            "Pulping & Blending Line","Cooking & Pasteurisation Line",
            "Frying & Seasoning Line","Filling & Sealing Line",
            "Metal Detection & Quality Lab","Carton Packing & Cold Dispatch",
        ]
        operation_names=[
            "Receiving & Incoming Inspection","Wash, Sort & Prepare",
            "Pulping & Recipe Blending","Cooking & Pasteurisation",
            "Slicing, Frying & Seasoning","Filling & Sealing",
            "Metal Detection & Final QC","Carton Packing & Dispatch",
        ]
        script=f"""
company={company!r}
item_codes={item_codes!r}
asset_categories={asset_categories!r}
workstation_names={workstation_names!r}
operation_names={operation_names!r}
checks={{
 'Customer':({{}},['customer_name','customer_group','territory','customer_type']),
 'Supplier':({{}},['supplier_name','supplier_group','country','supplier_type']),
 'Employee':({{'company':company}},['first_name','last_name','gender','date_of_birth','date_of_joining','designation','department','cell_number','company_email']),
 'Address':({{}},['address_title','address_type','address_line1','city','state','country','pincode']),
 'Routing':({{}},['routing_name','operations']),
 'BOM':({{'docstatus':1}},['item','quantity','routing','items']),
}}
issues=[]
def check_doc(dt,name,fields):
 if not frappe.db.exists(dt,name):
  issues.append(dt+' '+name+': missing record'); return
 doc=frappe.get_doc(dt,name)
 for field in fields:
  if not doc.meta.has_field(field): continue
  value=doc.get(field)
  if value in (None,'') or (isinstance(value,(list,tuple)) and not value):
   issues.append(dt+' '+name+': missing '+field)
for code in item_codes:
 check_doc('Item',code,['item_name','item_group','stock_uom','description'])
for category in asset_categories:
 check_doc('Item','AST-'+category,['item_name','item_group','stock_uom','description'])
for name in workstation_names:
 check_doc('Workstation',name,['workstation_name','description','workstation_costs'])
 if frappe.db.exists('Workstation',name):
  doc=frappe.get_doc('Workstation',name)
  if not doc.workstation_costs:
   issues.append('Workstation '+name+': no operating cost rows')
for name in operation_names:
 check_doc('Operation',name,['workstation','description'])
for dt in ('Customer','Supplier'):
 names=frappe.get_all(dt,pluck='name')
 for name in names:
  # All party records in this company site are seeded by this industry.
  pass
party_names=[]
for dt in ('Customer','Supplier'):
 party_names.extend(frappe.get_all(dt,pluck='name'))
contact_names=frappe.get_all('Dynamic Link',filters={{
 'link_doctype':['in',['Customer','Supplier']],
 'link_name':['in',party_names],
 'parenttype':'Contact'
}},pluck='parent',distinct=True) if party_names else []
for name in contact_names:
 check_doc('Contact',name,['first_name','last_name','salutation','designation'])
for dt,filters,fields in [
 ('Customer',{{}},['customer_name','customer_group','territory','customer_type']),
 ('Supplier',{{}},['supplier_name','supplier_group','country','supplier_type']),
 ('Employee',{{'company':company}},['first_name','last_name','gender','date_of_birth','date_of_joining','designation','department','cell_number','company_email']),
 ('Address',{{}},['address_title','address_type','address_line1','city','state','country','pincode']),
 ('Routing',{{}},['routing_name','operations']),
 ('BOM',{{'docstatus':1}},['item','quantity','routing','items']),
]:
 names=frappe.get_all(dt,filters=filters,pluck='name')
 if not names: issues.append(dt+': no records')
 for name in names: check_doc(dt,name,fields)
print('FOOD PROCESSING MASTER DATA COMPLETENESS: '+str(len(issues))+' issue(s)')
for issue in issues[:100]: print('INCOMPLETE '+issue)
if issues: raise SystemExit('Food-processing master data completeness audit failed')
"""
        self._exec(script,timeout=300)
