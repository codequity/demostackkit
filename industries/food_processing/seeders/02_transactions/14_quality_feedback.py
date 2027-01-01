"""Quality Feedback from customers, suppliers, and internal audits."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date


class QualityFeedbackSeeder(BaseTransactionSeeder):
    label = "Food Quality Feedbacks"
    priority = 244
    _volume_attr = "quality_feedbacks"
    default_volume = 10

    # Equal distribution across all valid ERPNext Quality Feedback statuses
    _QF_STATUS_WEIGHTS = {
        "draft": 1/3,
        "submitted": 1/3,
        "cancelled": 1/3,
    }

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("quality_feedback_template_names"):
            errs.append("quality_feedback_template_names not in cache — run QualityFeedbackTemplateSeeder first")
        if not self.ctx.cache_get("customer_names"):
            errs.append("customer_names not in cache — run CustomerSeeder first")
        if not self.ctx.cache_get("supplier_names"):
            errs.append("supplier_names not in cache — run SupplierSeeder first")
        return errs

    def run(self) -> None:
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        templates = self.ctx.cache_get("quality_feedback_template_names", [])
        customers = self.ctx.cache_get("customer_names", [])
        suppliers = self.ctx.cache_get("supplier_names", [])
        employees = self.ctx.cache_get("employee_names", [])

        if not templates:
            return

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        records = []
        status_choices = list(self._QF_STATUS_WEIGHTS.keys())
        status_weights = list(self._QF_STATUS_WEIGHTS.values())

        for i in range(self.volume):
            template = rng.choice(templates)
            doc_type = rng.choice(["Customer", "User"])  # User for internal audit

            if doc_type == "Customer" and customers:
                doc_name = rng.choice(customers)
            elif employees:
                doc_name = rng.choice(employees)
            else:
                doc_name = "Administrator"

            state = rng.choices(status_choices, weights=status_weights, k=1)[0]

            # Map state to ERPNext Quality Feedback status
            if state == "draft":
                should_submit = False
                should_cancel = False
            elif state == "submitted":
                should_submit = True
                should_cancel = False
            else:  # cancelled
                should_submit = True  # must submit first to cancel
                should_cancel = True

            date_val = start + timedelta(days=rng.randint(0, span))

            # Get parameters for this template
            template_params = {
                "Supplier Quality Assessment": ["Material Quality", "Documentation Completeness", "Delivery Timeliness", "Packaging Condition", "Communication & Responsiveness"],
                "Customer Satisfaction Survey": ["Product Taste & Quality", "Packaging Appearance", "Delivery Condition", "Order Accuracy", "Overall Satisfaction"],
                "Internal Audit Checklist": ["GMP Compliance", "HACCP Records", "Housekeeping Standards", "Equipment Calibration", "Personnel Hygiene"],
                "Product Quality Feedback": ["Flavor Profile", "Texture/Consistency", "Color & Appearance", "Shelf Life Performance", "Packaging Integrity"],
            }
            params = template_params.get(template, ["Parameter 1", "Parameter 2"])

            parameters = []
            for param in params:
                parameters.append({
                    "parameter": param,
                    "rating": str(rng.randint(3, 5)),
                    "feedback": rng.choice([
                        "Meets all requirements.",
                        "Minor improvement opportunity identified.",
                        "Exceeds expectations.",
                        "Consistent quality observed.",
                        "Requires attention on next delivery.",
                    ]),
                })

            records.append({
                "template": template,
                "document_type": doc_type,
                "document_name": doc_name,
                "date": date_val.isoformat(),
                "parameters": parameters,
                "should_submit": should_submit,
                "should_cancel": should_cancel,
            })

        payload = json.dumps(records)
        script = f"""
import json

records = json.loads('''{payload}''')
company = '{company}'

created = errors = 0
for r in records:
    try:
        qf = frappe.get_doc({{
            'doctype': 'Quality Feedback',
            'company': company,
            'template': r['template'],
            'document_type': r['document_type'],
            'document_name': r['document_name'],
        }})

        for param in r['parameters']:
            qf.append('parameters', {{
                'parameter': param['parameter'],
                'rating': param['rating'],
                'feedback': param['feedback'],
            }})

        qf.insert(ignore_permissions=True)
        if r['should_submit']:
            qf.submit()
        if r.get('should_cancel'):
            qf.cancel()
        created += 1
    except Exception as e:
        print(f'WARN Quality Feedback {{r["template"]}}: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Quality Feedbacks: created={{created}}, errors={{errors}}')
"""
        self._exec(script)
        self.ctx.cache_set("quality_feedback_names", [f"{r['template']}-{i}" for i, r in enumerate(json.loads(payload))])