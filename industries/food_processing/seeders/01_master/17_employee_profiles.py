"""Enrich every seeded food-processing Employee with business contact information."""
from __future__ import annotations
import json
from demostackkit.seeder.base import BaseMasterSeeder

class EmployeeProfileSeeder(BaseMasterSeeder):
    label="Food Employee Contact Profiles"
    priority=86
    def run(self):
        names=[("Ananya","Rao"),("Rohit","Kulkarni"),("Divya","Nair"),("Suresh","Hegde"),("Manoj","Patil"),("Kavya","Shetty"),("Imran","Khan"),("Ramesh","Gowda"),("Pooja","Verma"),("Sunil","Das"),("Meera","Iyer"),("Nikhil","Bhat"),("Farah","Shaikh"),("Sneha","Reddy"),("Arvind","Menon"),("Neha","Jain"),("Prakash","Naik"),("Joseph","Mathew"),("Priya","Sharma"),("Kiran","Desai"),("Ayesha","Khan"),("Vikram","Joshi"),("Lakshmi","Rao"),("Amit","Paul"),("Ganesh","Murthy"),("Deepak","Yadav"),("Sana","Begum")]
        payload=json.dumps(names); company=self.ctx.industry_config.company.name
        script=f"""
import json
people=json.loads('''{payload}'''); company={company!r}; updated=missing=0
for i,(first,last) in enumerate(people,1):
 name=frappe.db.get_value('Employee',{{'employee_name':first+' '+last,'company':company}},'name')
 if not name: missing+=1; continue
 doc=frappe.get_doc('Employee',name)
 values={{'cell_number':'+91 984500'+str(1000+i).zfill(4),'personal_email':first.lower()+'.'+last.lower()+'@mail.foodprocessing.demo','company_email':first.lower()+'.'+last.lower()+'@foodprocessing.demo','prefered_contact_email':'Company Email'}}
 for field,value in values.items():
  if field in {{df.fieldname for df in doc.meta.fields}} and not doc.get(field): doc.set(field,value)
 doc.save(ignore_permissions=True); updated+=1
frappe.db.commit()
print('Employee profiles enriched='+str(updated)+', missing employees='+str(missing))
if missing: raise SystemExit('Employee profile enrichment missing '+str(missing)+' employee(s)')
"""
        self._exec(script,timeout=300)
