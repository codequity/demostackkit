"""Non Conformance records for food safety deviations."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

# Equal distribution across all valid ERPNext Non Conformance statuses
_NC_STATUS_WEIGHTS = {"draft": 0.333, "submitted": 0.333, "cancelled": 0.334}

class NonConformanceSeeder(BaseTransactionSeeder):
    label = "Food Non Conformances"
    priority = 241
    _volume_attr = "non_conformances"
    default_volume = 6

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("quality_procedure_names"):
            errs.append("quality_procedure_names not in cache — run QualityProcedureSeeder first")
        if not self.ctx.cache_get("employee_names"):
            errs.append("employee_names not in cache — run EmployeeSeeder first")
        return errs

    def run(self) -> None:
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        procedures = self.ctx.cache_get("quality_procedure_names", [])
        employees = self.ctx.cache_get("employee_names", [])

        if not procedures:
            return

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        nc_subjects = [
            "Mango juice Brix reading 16.5 °Bx — exceeds upper specification limit",
            "Tomato ketchup pH 4.65 — above critical limit of 4.5",
            "Potato chip pouch seal failure detected on line 3",
            "Incoming mango pulp temperature 12°C — exceeds 5°C limit",
            "Metal detector sensitivity test failed on ketchup line",
            "Sugar bag torn — foreign material risk in raw material store",
            "Juice bottle cap torque below minimum specification",
            "Seasoning blend moisture 6.2% — exceeds 5% maximum",
            "Cold chain logger shows 3-hour excursion to 8°C during transit",
            "Sanitization ATP swab result > 100 RLU on filler nozzle",
        ]

        records = []
        for i in range(self.volume):
            subject = rng.choice(nc_subjects)
            proc = rng.choice(procedures)
            status = rng.choice(["Open", "Resolved", "Cancelled"])
            date_val = start + timedelta(days=rng.randint(0, span))
            employee = rng.choice(employees) if employees else "Quality Assurance Manager"

            # Assign state: draft, submitted, or cancelled
            doc_status = rng.choices(
                list(_NC_STATUS_WEIGHTS.keys()),
                weights=list(_NC_STATUS_WEIGHTS.values()),
                k=1,
            )[0]

            records.append({
                "subject": subject,
                "procedure": proc,
                "status": status,
                "date": date_val.isoformat(),
                "process_owner": employee,
                "details": f"Deviation detected during routine {proc.lower()}. "
                          f"Immediate containment: affected batch quarantined in Quality Hold warehouse. "
                          f"Root cause analysis initiated per CAPA procedure.",
                "corrective_action": rng.choice([
                    "Adjusted pasteurization time/temperature profile; re-validated CCP.",
                    "Recalibrated pH meter; re-tested affected batch; released after pass.",
                    "Replaced pouch sealing jaw; re-ran seal integrity test; 100% re-inspection.",
                    "Rejected incoming lot; supplier CAPA requested; alternate lot released.",
                    "Metal detector recalibrated; sensitivity validated with test spheres.",
                    "Bag quarantined; supplier notified for replacement; incoming inspection enhanced.",
                    "Capping head torque adjusted; 30-bottle verification run completed.",
                    "Seasoning blend rejected; supplier root cause analysis requested.",
                    "Truck refrigeration unit serviced; temperature mapping re-performed.",
                    "CIP cycle parameters optimized; post-sanitization verification passed.",
                ]),
                "preventive_action": rng.choice([
                    "Updated CCP monitoring frequency from hourly to 30-minute intervals.",
                    "Added daily pH meter verification against buffer standards.",
                    "Implemented predictive maintenance schedule for sealing equipment.",
                    "Enhanced supplier audit program with focus on cold chain compliance.",
                    "Installed continuous metal detector performance monitoring.",
                    "Added incoming bag integrity check at receiving dock.",
                    "Implemented statistical process control on capping torque.",
                    "Added moisture testing at supplier loading point.",
                    "Installed real-time GPS temperature tracking on all refrigerated shipments.",
                    "Upgraded ATP monitoring to rapid hygiene verification system.",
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
        nc = frappe.get_doc({{
            'doctype': 'Non Conformance',
            'company': company,
            'subject': r['subject'],
            'procedure': r['procedure'],
            'status': r['status'],
            'details': r['details'],
            'corrective_action': r['corrective_action'],
            'preventive_action': r['preventive_action'],
        }})
        doc_status = r.get('doc_status', 'submitted')
        if doc_status == 'draft':
            # Keep as draft (docstatus = 0)
            nc.insert(ignore_permissions=True)
        elif doc_status == 'submitted':
            nc.insert(ignore_permissions=True)
            nc.submit()
        elif doc_status == 'cancelled':
            nc.insert(ignore_permissions=True)
            nc.submit()
            nc.cancel()
        created += 1
    except Exception as e:
        print(f'WARN Non Conformance {{r["subject"][:40]}}: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Non Conformances: created={{created}}, errors={{errors}}')
"""
        self._exec(script)