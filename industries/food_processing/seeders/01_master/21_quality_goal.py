"""Quality Goals for FreshHarvest Foods food safety and manufacturing KPIs."""
from __future__ import annotations
import json
from demostackkit.seeder.base import BaseMasterSeeder

QUALITY_GOALS = [
    {
        "goal": "Zero Critical Food Safety Incidents",
        "frequency": "Monthly",
        "procedure": "HACCP Critical Control Point Monitoring",
        "description": "Maintain zero critical deviations at pasteurization, metal detection, and fill weight CCPs.",
    },
    {
        "goal": "First Pass Yield 98 Percent",
        "frequency": "Monthly",
        "procedure": "Raw Material Incoming Inspection",
        "description": "Achieve 98% or higher first pass yield on all production lines.",
    },
    {
        "goal": "Customer Complaints Less Than 5 Per Month",
        "frequency": "Monthly",
        "procedure": "Batch Traceability Protocol",
        "description": "Reduce customer quality complaints to fewer than 5 per month through traceability and process control.",
    },
    {
        "goal": "On-Time Delivery 95 Percent",
        "frequency": "Monthly",
        "procedure": "Cold Chain Monitoring",
        "description": "Ensure 95% of orders ship on time with correct cold chain integrity.",
    },
    {
        "goal": "Equipment OEE 85 Percent",
        "frequency": "Monthly",
        "procedure": "Equipment Sanitization",
        "description": "Maintain Overall Equipment Effectiveness of 85% or higher across all production lines.",
    },
    {
        "goal": "Supplier Quality Rating 4.5 of 5",
        "frequency": "Quarterly",
        "procedure": "Raw Material Incoming Inspection",
        "description": "Maintain average supplier quality rating of 4.5 or higher through incoming inspection and feedback.",
    },
]

class QualityGoalSeeder(BaseMasterSeeder):
    label = "Food Quality Goals"
    priority = 56  # After Quality Procedures (55)

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("company_name"):
            errs.append("company_name not in cache")
        if not self.ctx.cache_get("quality_procedure_names"):
            errs.append("quality_procedure_names not in cache — run QualityProcedureSeeder first")
        return errs

    def run(self) -> None:
        cfg = self.ctx.industry_config
        company = self.ctx.cache_get("company_name", cfg.company.name)
        procedures = self.ctx.cache_get("quality_procedure_names", [])

        # Filter goals to only use existing procedures
        valid_goals = []
        for g in QUALITY_GOALS:
            if g["procedure"] in procedures:
                valid_goals.append(g)
            else:
                # Find a fallback procedure
                for p in procedures:
                    if p not in [vg["procedure"] for vg in valid_goals]:
                        g = dict(g)
                        g["procedure"] = p
                        valid_goals.append(g)
                        break

        payload_json = json.dumps(valid_goals)

        script = f"""
import json

goals = json.loads('''{payload_json}''')
company = '{company}'

created = skipped = 0
for g in goals:
    name = g['goal']
    if frappe.db.exists('Quality Goal', name):
        skipped += 1
        continue
    
    doc = frappe.get_doc({{
        'doctype': 'Quality Goal',
        'goal': name,
        'frequency': g['frequency'],
        'procedure': g['procedure'],
        'description': g['description'],
    }})
    doc.insert(ignore_permissions=True)
    created += 1

frappe.db.commit()
print(f'Quality Goals: created={{created}}, skipped={{skipped}}')
"""
        self._exec(script)
        self.ctx.cache_set("quality_goal_names", [g["goal"] for g in valid_goals])
