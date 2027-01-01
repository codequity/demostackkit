"""Quality Actions (Corrective/Preventive) linked to Reviews, Feedbacks, Goals, and Procedures."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

# Equal distribution across all valid ERPNext Quality Action statuses
_QA_STATUS_WEIGHTS = {"draft": 0.333, "submitted": 0.333, "cancelled": 0.334}

class QualityActionSeeder(BaseTransactionSeeder):
    label = "Food Quality Actions"
    priority = 242
    _volume_attr = "quality_actions"
    default_volume = 8

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("quality_review_names"):
            # Not strictly required, but useful
            pass
        if not self.ctx.cache_get("quality_goal_names"):
            pass
        if not self.ctx.cache_get("quality_procedure_names"):
            errs.append("quality_procedure_names not in cache — run QualityProcedureSeeder first")
        if not self.ctx.cache_get("employee_names"):
            errs.append("employee_names not in cache — run EmployeeSeeder first")
        return errs

    def run(self) -> None:
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        reviews = self.ctx.cache_get("quality_review_names", [])
        goals = self.ctx.cache_get("quality_goal_names", [])
        procedures = self.ctx.cache_get("quality_procedure_names", [])
        feedbacks = self.ctx.cache_get("quality_feedback_names", [])
        employees = self.ctx.cache_get("employee_names", [])

        if not procedures:
            return

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        action_types = ["Corrective", "Preventive"]
        resolutions = [
            "Corrective action implemented and verified effective through follow-up testing.",
            "Process parameters adjusted; SOP updated; operators retrained.",
            "Supplier corrective action received and accepted; incoming inspection enhanced.",
            "Equipment recalibrated and validated; preventive maintenance scheduled.",
            "New inspection point added to process flow; documented in HACCP plan.",
            "Raw material specification tightened; supplier agreement amended.",
            "Packaging material changed to higher barrier specification; validated.",
            "Sanitization procedure revised with increased chemical concentration; verified.",
        ]

        records = []
        for _ in range(self.volume):
            action_type = rng.choice(action_types)
            proc = rng.choice(procedures)
            status = rng.choice(["Open", "Completed"])
            date_val = start + timedelta(days=rng.randint(0, span))
            responsible = rng.choice(employees) if employees else "Quality Assurance Manager"
            completion = date_val + timedelta(days=rng.randint(1, 14))

            # Optionally link to a review, goal, or feedback
            linked = {}
            link_type = rng.choice(["review", "goal", "procedure", "none"])
            if link_type == "review" and reviews:
                linked["review"] = rng.choice(reviews)
            elif link_type == "goal" and goals:
                linked["goal"] = rng.choice(goals)
            elif link_type == "feedback" and feedbacks:
                linked["feedback"] = rng.choice(feedbacks)
            # Always have procedure
            linked["procedure"] = proc

            # Assign state: draft, submitted, or cancelled
            doc_status = rng.choices(
                list(_QA_STATUS_WEIGHTS.keys()),
                weights=list(_QA_STATUS_WEIGHTS.values()),
                k=1,
            )[0]

            records.append({
                "corrective_preventive": action_type,
                "status": status,
                "date": date_val.isoformat(),
                "completion_by": completion.isoformat(),
                "responsible": responsible,
                "resolution": rng.choice(resolutions),
                "doc_status": doc_status,
                **linked,
            })

        payload = json.dumps(records)
        script = f"""
import json

records = json.loads('''{payload}''')
company = '{company}'

created = errors = 0
for r in records:
    try:
        qa = frappe.get_doc({{
            'doctype': 'Quality Action',
            'company': company,
            'corrective_preventive': r['corrective_preventive'],
            'status': r['status'],
            'date': r['date'],
            'completion_by': r.get('completion_by'),
            'responsible': r['responsible'],
            'resolution': r['resolution'],
        }})

        # Optional links
        if r.get('review'):
            qa.review = r['review']
        if r.get('goal'):
            qa.goal = r['goal']
        if r.get('feedback'):
            qa.feedback = r['feedback']
        if r.get('procedure'):
            qa.procedure = r['procedure']

        doc_status = r.get('doc_status', 'submitted')
        if doc_status == 'draft':
            # Keep as draft (docstatus = 0)
            qa.insert(ignore_permissions=True)
        elif doc_status == 'submitted':
            qa.insert(ignore_permissions=True)
            qa.submit()
        elif doc_status == 'cancelled':
            qa.insert(ignore_permissions=True)
            qa.submit()
            qa.cancel()
        created += 1
    except Exception as e:
        print(f'WARN Quality Action {{r["corrective_preventive"]}}: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Quality Actions: created={{created}}, errors={{errors}}')
"""
        self._exec(script)