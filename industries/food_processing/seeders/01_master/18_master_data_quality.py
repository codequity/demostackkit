"""Fail the food-processing master phase if curated records lack key business fields."""
from __future__ import annotations
from demostackkit.seeder.base import BaseMasterSeeder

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
 'Contact':({{}},['first_name','last_name','salutation','designation']),
 'Address':({{}},['address_title','address_type','address_line1','city','state','country','pincode']),
 'Employee':({{'company':company}},['first_name','last_name','gender','date_of_birth','date_of_joining','designation','department','cell_number','company_email']),
 'Workstation':({{}},['workstation_name','description','hour_rate_labour','hour_rate_electricity']),
 'Operation':({{}},['operation','workstation','description','operating_cost']),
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
print('FOOD PROCESSING MASTER DATA COMPLETENESS: '+str(len(issues))+' issue(s)')
for issue in issues[:100]: print('INCOMPLETE '+issue)
if issues: raise SystemExit('Food-processing master data completeness audit failed')
"""
        self._exec(script,timeout=300)
