"""Create complete linked contacts and billing addresses for food-processing customers and suppliers."""
from __future__ import annotations
import csv, json
from demostackkit.seeder.base import BaseMasterSeeder

CUSTOMER_PEOPLE = [
("Ananya","Rao","Ms","Procurement Head"),("Rahul","Sharma","Mr","Category Manager"),
("Kavya","Shetty","Ms","Fresh Foods Buyer"),("Vikram","Nair","Mr","General Manager"),
("Pooja","Menon","Ms","F&B Procurement Manager"),("Arjun","Iyer","Mr","Purchase Manager"),
("Meera","Kulkarni","Ms","Supply Chain Head"),("Kiran","Desai","Mr","Distribution Manager"),
("Ayesha","Khan","Ms","Commercial Manager"),("Sandeep","Reddy","Mr","E-commerce Category Lead"),
("Nisha","Patil","Ms","Vendor Manager"),("Joseph","Mathew","Mr","Catering Operations Head"),
("Divya","Gowda","Ms","Institutional Sales Manager"),("Prakash","Naik","Mr","Wholesale Buyer"),
("Sneha","Verma","Ms","Retail Operations Manager"),("Manoj","Hegde","Mr","Hotel Procurement Manager"),
("Farah","Shaikh","Ms","Merchandising Manager"),("Amit","Paul","Mr","Store Operations Head")]
SUPPLIER_PEOPLE = [
("Ramesh","Gowda","Mr","Farm Operations Manager"),("Lakshmi","Hegde","Ms","Cooperative Secretary"),
("Suresh","Naik","Mr","Grower Relations Manager"),("Nitin","Kulkarni","Mr","Agri Procurement Lead"),
("Anita","Desai","Ms","Sales Manager"),("Deepak","Joshi","Mr","Food Ingredients Specialist"),
("Shalini","Rao","Ms","Key Account Manager"),("Imran","Khan","Mr","Commercial Manager"),
("Pallavi","Shetty","Ms","Packaging Sales Manager"),("Vivek","Menon","Mr","Business Development Manager"),
("Neha","Jain","Ms","Customer Service Manager"),("Ganesh","Murthy","Mr","Plant Sales Coordinator")]
CITIES=[("Bengaluru","Karnataka","560001"),("Mysuru","Karnataka","570001"),
("Mangaluru","Karnataka","575001"),("Hubballi","Karnataka","580020"),
("Chennai","Tamil Nadu","600001"),("Hyderabad","Telangana","500001")]

class FoodPartyContactAddressSeeder(BaseMasterSeeder):
    label="Food Customer & Supplier Contacts and Addresses"
    priority=56
    def validate(self):
        cfg=self.ctx.industry_config
        return [f"Missing party CSV: {cfg.industry_dir / rel}" for rel in (cfg.data.customers,cfg.data.suppliers) if not (cfg.industry_dir / rel).is_file()]
    def run(self):
        cfg=self.ctx.industry_config; parties=[]
        for dt,rel,nf,gf,people in (("Customer",cfg.data.customers,"customer_name","customer_group",CUSTOMER_PEOPLE),("Supplier",cfg.data.suppliers,"supplier_name","supplier_group",SUPPLIER_PEOPLE)):
            with (cfg.industry_dir/rel).open(newline="",encoding="utf-8") as f: rows=list(csv.DictReader(f))
            for i,row in enumerate(rows):
                first,last,sal,designation=people[i%len(people)]; city,state,pin=CITIES[i%len(CITIES)]
                parties.append({"doctype":dt,"name":row[nf].strip(),"group":row[gf].strip(),"first":first,"last":last,"salutation":sal,"designation":designation,"email":f"{first.lower()}.{last.lower()}@foodprocessing.demo","city":city,"state":state,"pin":pin,"index":i})
        payload=json.dumps(parties)
        script=f"""
import json
parties=json.loads('''{payload}''')
counts={{'contact_new':0,'contact_updated':0,'address_new':0,'address_updated':0}}
errors=[]
def linked(doctype,party_type,party_name):
 rows=frappe.get_all('Dynamic Link',filters={{'link_doctype':party_type,'link_name':party_name,'parenttype':doctype}},fields=['parent'],order_by='idx asc',limit=1)
 return rows[0].parent if rows else None
for p in parties:
 dt,name=p['doctype'],p['name']
 if not frappe.db.exists(dt,name):
  errors.append(dt+' missing: '+name); continue
 try:
  sal=p['salutation']
  if not frappe.db.exists('Salutation',sal):
   frappe.get_doc({{'doctype':'Salutation','salutation':sal}}).insert(ignore_permissions=True)
  email=p['email']; phone='+91 80 '+str(41000000+p['index']).zfill(8); mobile='+91 98'+str(10000000+p['index']).zfill(8)
  cn=linked('Contact',dt,name)
  c=frappe.get_doc('Contact',cn) if cn else frappe.new_doc('Contact')
  if cn: counts['contact_updated']+=1
  else:
   c.append('links',{{'link_doctype':dt,'link_name':name}}); counts['contact_new']+=1
  c.first_name=p['first']; c.last_name=p['last']; c.salutation=sal; c.designation=p['designation']
  c.is_primary_contact=1
  emails={{(x.email_id or '').lower() for x in c.email_ids}}
  if email.lower() not in emails: c.append('email_ids',{{'email_id':email,'is_primary':1 if not emails else 0}})
  phones={{x.phone for x in c.phone_nos if x.phone}}
  if phone not in phones: c.append('phone_nos',{{'phone':phone,'is_primary_phone':1 if not phones else 0}})
  if mobile not in phones: c.append('phone_nos',{{'phone':mobile,'is_primary_mobile_no':1}})
  c.save(ignore_permissions=True) if cn else c.insert(ignore_permissions=True)
  an=linked('Address',dt,name)
  a=frappe.get_doc('Address',an) if an else frappe.new_doc('Address')
  if an: counts['address_updated']+=1
  else:
   a.append('links',{{'link_doctype':dt,'link_name':name}}); counts['address_new']+=1
  a.address_title=name; a.address_type='Billing'
  a.address_line1=str(10+p['index']*3)+' '+name.split()[0]+' Industrial Estate'
  a.address_line2='Food Processing and Distribution Zone'
  a.city=p['city']; a.state=p['state']; a.country='India'; a.pincode=p['pin']
  a.email_id=email; a.phone=phone; a.is_primary_address=1
  a.save(ignore_permissions=True) if an else a.insert(ignore_permissions=True)
  party=frappe.get_doc(dt,name); fields={{df.fieldname for df in party.meta.fields}}
  for fn in ('customer_primary_contact','supplier_primary_contact'):
   if fn in fields: party.set(fn,c.name)
  for fn in ('customer_primary_address','supplier_primary_address'):
   if fn in fields: party.set(fn,a.name)
  party.save(ignore_permissions=True)
 except Exception as exc: errors.append(dt+' '+name+': '+str(exc).splitlines()[0][:200])
frappe.db.commit()
print('Food party profiles: '+str(counts))
if errors: raise SystemExit('Food party profile errors: '+' | '.join(errors[:10]))
"""
        self._exec(script,timeout=300)
