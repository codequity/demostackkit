"""Fail the food-processing master phase if curated records lack key business fields."""
from __future__ import annotations
from demostackkit.seeder.base import BaseMasterSeeder

FOOD_OPERATIONS = [
    "Receiving & Incoming Inspection", "Wash, Sort & Prepare",
    "Pulping & Recipe Blending", "Cooking & Pasteurisation",
    "Slicing, Frying & Seasoning", "Filling & Sealing",
    "Metal Detection & Final QC", "Carton Packing & Dispatch",
]

class FoodMasterDataQualitySeeder(BaseMasterSeeder):
    label="Food Master Data Completeness Audit"
    priority=90
    def run(self):
        company=self.ctx.industry_config.company.name
        script=f"""
company={company!r}
checks={{
 'Customer':({{}},['customer_name','customer_group','territory','customer_type']),
 'Supplier':({{}},['supplier_name','supplier_group','country','supplier_type']),
 'Item':({{}},['item_name','item_group','stock_uom','description']),
 'Address':({{}},['address_title','address_type','address_line1','city','state','country','pincode']),
 'Employee':({{'company':company}},['first_name','last_name','gender','date_of_birth','date_of_joining','designation','department','cell_number','company_email']),
 'Workstation':({{}},['workstation_name','description','hour_rate_labour','hour_rate_electricity']),
 'Routing':({{}},['routing_name','operations']),
 'BOM':({{'docstatus':1}},['item','quantity','routing','items']),
}}
issues=[]
for dt,(filters,fields) in checks.items():
 if not frappe.db.exists('DocType',dt): issues.append(dt+': DocType unavailable'); continue
 meta=frappe.get_meta(dt); fields=[f for f in fields if meta.has_field(f)]
 names=frappe.get_all(dt,filters=filters,pluck='name')
 if not names: issues.append(dt+': no records'); continue
 for name in names:
  doc=frappe.get_doc(dt,name)
  for field in fields:
   value=doc.get(field)
   if value in (None,'') or (isinstance(value,(list,tuple)) and not value):
    issues.append(dt+' '+name+': missing '+field)
# Audit only Contacts linked to the configured food-processing parties.
party_names=[]
for dt in ('Customer','Supplier'):
 party_names.extend(frappe.get_all(dt,pluck='name'))
contact_names=frappe.get_all('Dynamic Link',filters={{
 'link_doctype':['in',['Customer','Supplier']],
 'link_name':['in',party_names],
 'parenttype':'Contact'
}},pluck='parent',distinct=True) if party_names else []
for name in contact_names:
 doc=frappe.get_doc('Contact',name)
 for field in ('first_name','last_name','salutation','designation'):
  if doc.meta.has_field(field) and not doc.get(field):
   issues.append('Contact '+name+': missing '+field)
# Audit only the eight food-processing operations, not unrelated ERPNext defaults.
for name in {FOOD_OPERATIONS!r}:
 if not frappe.db.exists('Operation',name):
  issues.append('Operation '+name+': no record'); continue
 doc=frappe.get_doc('Operation',name)
 for field in ('operation','workstation','description','operating_cost'):
  if doc.meta.has_field(field) and not doc.get(field):
   issues.append('Operation '+name+': missing '+field)
print('FOOD PROCESSING MASTER DATA COMPLETENESS: '+str(len(issues))+' issue(s)')
for issue in issues[:100]: print('INCOMPLETE '+issue)
if issues: raise SystemExit('Food-processing master data completeness audit failed')
"""
        self._exec(script,timeout=300)
