"""Quality Procedures for food safety and manufacturing processes."""
from __future__ import annotations
import json
from demostackkit.seeder.base import BaseMasterSeeder

QUALITY_PROCEDURES = [
    {
        "quality_procedure_name": "Raw Material Incoming Inspection",
        "description": (
            "Standard procedure for inspecting incoming raw materials including "
            "mango pulp, tomatoes, potatoes, sugar, spices, and packaging materials. "
            "Covers visual inspection, temperature checks, documentation verification, "
            "and sampling for laboratory testing."
        ),
        "process_owner": "Quality Assurance Manager",
    },
    {
        "quality_procedure_name": "Brix Testing Procedure",
        "description": (
            "Procedure for measuring soluble solids content (°Bx) in mango juice "
            "and tomato ketchup using a calibrated refractometer. Includes sample "
            "preparation, temperature correction, and acceptance criteria (11-16 °Bx)."
        ),
        "process_owner": "QC Technician",
    },
    {
        "quality_procedure_name": "pH Testing Procedure",
        "description": (
            "Procedure for measuring pH of food products using a calibrated pH meter. "
            "Applies to mango juice (target 3.2-4.5), tomato ketchup, and potato chip "
            "seasoning. Includes calibration, sample preparation, and electrode maintenance."
        ),
        "process_owner": "QC Technician",
    },
    {
        "quality_procedure_name": "Net Weight Verification",
        "description": (
            "Procedure for verifying net weight of filled containers (bottles, pouches) "
            "using calibrated checkweighers. Applies to 1L juice bottles, 1kg ketchup "
            "pouches, and 200g chip pouches. Acceptance: 95-105% of declared weight."
        ),
        "process_owner": "Packaging Operator",
    },
    {
        "quality_procedure_name": "Moisture Content Testing",
        "description": (
            "Procedure for measuring moisture content in potato chips using "
            "oven-drying method. Target: 1-5% moisture for crisp texture and shelf stability."
        ),
        "process_owner": "QC Technician",
    },
    {
        "quality_procedure_name": "Packaging Integrity Inspection",
        "description": (
            "Procedure for inspecting packaging seal integrity, cap torque, pouch seal "
            "strength, and nitrogen flush verification. Includes visual inspection, "
            "bubble test for pouches, and headspace oxygen analysis."
        ),
        "process_owner": "Packaging Operator",
    },
    {
        "quality_procedure_name": "Batch Traceability Protocol",
        "description": (
            "End-to-end traceability procedure linking raw material batches through "
            "production to finished goods. Covers batch recording, genealogy tracking, "
            "and mock recall execution per FSSAI requirements."
        ),
        "process_owner": "Quality Assurance Manager",
    },
    {
        "quality_procedure_name": "Cold Chain Monitoring",
        "description": (
            "Procedure for monitoring temperature during storage and distribution of "
            "temperature-sensitive products. Includes data logger placement, temperature "
            "limits, deviation handling, and record retention."
        ),
        "process_owner": "Cold Chain Coordinator",
    },
    {
        "quality_procedure_name": "Equipment Sanitization",
        "description": (
            "Clean-in-place (CIP) and clean-out-of-place (COP) procedures for all "
            "food contact surfaces. Covers chemical concentrations, contact times, "
            "rinse verification, and ATP swab testing."
        ),
        "process_owner": "Sanitation Operator",
    },
    {
        "quality_procedure_name": "HACCP Critical Control Point Monitoring",
        "description": (
            "Monitoring procedures for identified CCPs: pasteurization temperature/time, "
            "metal detection, and fill weight. Includes critical limits, monitoring "
            "frequency, corrective actions, and record-keeping."
        ),
        "process_owner": "Food Safety Officer",
    },
]

# Mapping from designation to user email (for process_owner Link to User)
# Use existing users from the system; fallback to Administrator
PROCESS_OWNER_MAP = {
    "Quality Assurance Manager": "purchase@foodprocessing.demo",
    "QC Technician": "sales@foodprocessing.demo",
    "Packaging Operator": "quality@foodprocessing.demo",
    "Food Safety Officer": "production.manager@foodprocessing.demo",
    "Sanitation Operator": "Administrator",
    "Cold Chain Coordinator": "Administrator",
}

class QualityProcedureSeeder(BaseMasterSeeder):
    label = "Food Quality Procedures"
    priority = 55  # After employees (80), before quality goals

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("company_name"):
            errs.append("company_name not in cache")
        return errs

    def run(self) -> None:
        cfg = self.ctx.industry_config
        company = self.ctx.cache_get("company_name", cfg.company.name)

        # Build procedures with resolved user emails
        procedures = []
        for p in QUALITY_PROCEDURES:
            proc = dict(p)
            proc["process_owner"] = PROCESS_OWNER_MAP.get(p["process_owner"], "Administrator")
            procedures.append(proc)

        payload_json = json.dumps(procedures)

        script = f"""
import json

procedures = json.loads('''{payload_json}''')
company = '{company}'

created = skipped = 0
for proc in procedures:
    name = proc['quality_procedure_name']
    if frappe.db.exists('Quality Procedure', name):
        skipped += 1
        continue
    
    doc = frappe.get_doc({{
        'doctype': 'Quality Procedure',
        'quality_procedure_name': name,
        'description': proc['description'],
        'process_owner': proc['process_owner'],
    }})
    doc.insert(ignore_permissions=True)
    created += 1

frappe.db.commit()
print(f'Quality Procedures: created={{created}}, skipped={{skipped}}')
"""
        self._exec(script)
        self.ctx.cache_set("quality_procedure_names", [p["quality_procedure_name"] for p in QUALITY_PROCEDURES])
