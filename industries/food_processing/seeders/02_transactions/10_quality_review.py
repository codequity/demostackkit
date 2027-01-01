"""Quality Reviews linking goals, procedures, and reviews."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

# Equal distribution across all valid ERPNext Quality Review statuses
_QUALITY_REVIEW_STATUS_WEIGHTS = {"draft": 0.333, "submitted": 0.333, "cancelled": 0.334}

class QualityReviewSeeder(BaseTransactionSeeder):
    label = "Food Quality Reviews"
    priority = 240
    _volume_attr = "quality_reviews"
    default_volume = 12

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("quality_goal_names"):
            errs.append("quality_goal_names not in cache — run QualityGoalSeeder first")
        if not self.ctx.cache_get("quality_procedure_names"):
            errs.append("quality_procedure_names not in cache — run QualityProcedureSeeder first")
        return errs

    def run(self) -> None:
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        goals = self.ctx.cache_get("quality_goal_names", [])
        procedures = self.ctx.cache_get("quality_procedure_names", [])

        if not goals or not procedures:
            return

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        statuses = ["Open", "Passed", "Failed"]
        records = []
        for _ in range(self.volume):
            goal = rng.choice(goals)
            proc = rng.choice(procedures)
            status = rng.choice(statuses)
            date_val = start + timedelta(days=rng.randint(0, span))

            # Assign state: draft, submitted, or cancelled
            doc_status = rng.choices(
                list(_QUALITY_REVIEW_STATUS_WEIGHTS.keys()),
                weights=list(_QUALITY_REVIEW_STATUS_WEIGHTS.values()),
                k=1,
            )[0]

            records.append({
                "goal": goal,
                "procedure": proc,
                "status": status,
                "date": date_val.isoformat(),
                "additional_information": rng.choice([
                    "All parameters within specification limits.",
                    "Minor deviation in pH observed, corrective action initiated.",
                    "Packaging seal integrity marginal, batch held for review.",
                    "Brix reading at upper limit, process adjustment recommended.",
                    "Cold chain maintained throughout distribution.",
                    "Supplier documentation complete and verified.",
                ]),
                "doc_status": doc_status,
            })

        payload = json.dumps(records)
        script = f"""
import json

records = json.loads('''{payload}''')
company = '{company}'

created = errors = 0
for r in records:
    try:
        qi = frappe.get_doc({{
            'doctype': 'Quality Review',
            'company': company,
            'goal': r['goal'],
            'procedure': r['procedure'],
            'status': r['status'],
            'date': r['date'],
            'additional_information': r['additional_information'],
        }})
        doc_status = r.get('doc_status', 'submitted')
        if doc_status == 'draft':
            # Keep as draft (docstatus = 0)
            qi.insert(ignore_permissions=True)
        elif doc_status == 'submitted':
            qi.insert(ignore_permissions=True)
            qi.submit()
        elif doc_status == 'cancelled':
            qi.insert(ignore_permissions=True)
            qi.submit()
            qi.cancel()
        created += 1
    except Exception as e:
        print(f'WARN Quality Review {{r["goal"]}}: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Quality Reviews: created={{created}}, errors={{errors}}')
"""
        self._exec(script)