"""Quality Feedback Templates for supplier, customer, and internal audits."""
from __future__ import annotations
import json
from demostackkit.seeder.base import BaseMasterSeeder

QUALITY_FEEDBACK_TEMPLATES = [
    {
        "template": "Supplier Quality Assessment",
        "parameters": [
            {"parameter": "Material Quality", "mandatory": 1},
            {"parameter": "Documentation Completeness", "mandatory": 1},
            {"parameter": "Delivery Timeliness", "mandatory": 1},
            {"parameter": "Packaging Condition", "mandatory": 1},
            {"parameter": "Communication & Responsiveness", "mandatory": 0},
        ],
    },
    {
        "template": "Customer Satisfaction Survey",
        "parameters": [
            {"parameter": "Product Taste & Quality", "mandatory": 1},
            {"parameter": "Packaging Appearance", "mandatory": 1},
            {"parameter": "Delivery Condition", "mandatory": 1},
            {"parameter": "Order Accuracy", "mandatory": 1},
            {"parameter": "Overall Satisfaction", "mandatory": 1},
        ],
    },
    {
        "template": "Internal Audit Checklist",
        "parameters": [
            {"parameter": "GMP Compliance", "mandatory": 1},
            {"parameter": "HACCP Records", "mandatory": 1},
            {"parameter": "Housekeeping Standards", "mandatory": 1},
            {"parameter": "Equipment Calibration", "mandatory": 1},
            {"parameter": "Personnel Hygiene", "mandatory": 1},
        ],
    },
    {
        "template": "Product Quality Feedback",
        "parameters": [
            {"parameter": "Flavor Profile", "mandatory": 1},
            {"parameter": "Texture/Consistency", "mandatory": 1},
            {"parameter": "Color & Appearance", "mandatory": 1},
            {"parameter": "Shelf Life Performance", "mandatory": 1},
            {"parameter": "Packaging Integrity", "mandatory": 1},
        ],
    },
]

class QualityFeedbackTemplateSeeder(BaseMasterSeeder):
    label = "Food Quality Feedback Templates"
    priority = 57  # After Quality Goals

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("company_name"):
            errs.append("company_name not in cache")
        return errs

    def run(self) -> None:
        cfg = self.ctx.industry_config
        company = self.ctx.cache_get("company_name", cfg.company.name)

        payload_json = json.dumps(QUALITY_FEEDBACK_TEMPLATES)

        script = f"""
import json

templates = json.loads('''{payload_json}''')
company = '{company}'

created = skipped = 0
for tpl in templates:
    name = tpl['template']
    if frappe.db.exists('Quality Feedback Template', name):
        skipped += 1
        continue
    
    doc = frappe.get_doc({{
        'doctype': 'Quality Feedback Template',
        'template': name,
    }})
    
    for param in tpl['parameters']:
        doc.append('parameters', {{
            'parameter': param['parameter'],
        }})
    
    doc.insert(ignore_permissions=True)
    created += 1

frappe.db.commit()
print(f'Quality Feedback Templates: created={{created}}, skipped={{skipped}}')
"""
        self._exec(script)
        self.ctx.cache_set("quality_feedback_template_names", [t["template"] for t in QUALITY_FEEDBACK_TEMPLATES])
