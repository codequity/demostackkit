"""Asset Repairs for food processing machinery maintenance."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

# State distribution: 30% completed (submitted), 30% in_progress (submitted), 40% new (draft)
_ASSET_REPAIR_STATUS_WEIGHTS = {"completed": 0.30, "in_progress": 0.30, "new": 0.40}

class AssetRepairSeeder(BaseTransactionSeeder):
    label = "Food Asset Repairs"
    priority = 246
    _volume_attr = "asset_repairs"
    default_volume = 5

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("asset_names"):
            errs.append("asset_names not in cache — run AssetSeeder first")
        if not self.ctx.cache_get("employee_names"):
            errs.append("employee_names not in cache — run EmployeeSeeder first")
        return errs

    def run(self) -> None:
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        abbr = self.ctx.cache_get("company_abbr", self.ctx.industry_config.company.abbr)
        assets = self.ctx.cache_get("asset_names", [])
        employees = self.ctx.cache_get("employee_names", [])

        if not assets:
            return

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        repair_scenarios = [
            {
                "asset_type": "Pulping & Blending Line",
                "failure": "Bearing failure on main pulping rotor — excessive vibration and noise",
                "action": "Replaced main bearing assembly; rebalanced rotor; vibration analysis post-repair",
                "cost": 125000,
            },
            {
                "asset_type": "Cooking & Pasteurisation Line",
                "failure": "Plate heat exchanger gasket leak — cross-contamination risk",
                "action": "Complete gasket replacement; pressure tested at 1.5x operating pressure",
                "cost": 85000,
            },
            {
                "asset_type": "Frying & Seasoning Line",
                "failure": "Oil filtration pump motor burnout — loss of oil circulation",
                "action": "Replaced motor with IE3 efficiency class; aligned coupling; oil quality verified",
                "cost": 65000,
            },
            {
                "asset_type": "Filling & Sealing Line",
                "failure": "Capping head servo drive fault — inconsistent cap torque",
                "action": "Replaced servo drive and encoder; recalibrated torque profile; 1000-cap verification",
                "cost": 95000,
            },
            {
                "asset_type": "Cold Chain & Material Handling",
                "failure": "Refrigeration compressor high discharge pressure — condenser fouling",
                "action": "Chemical cleaning of condenser tubes; refrigerant charge verified; COP restored",
                "cost": 78000,
            },
            {
                "asset_type": "Quality Laboratory Equipment",
                "failure": "Refractometer calibration drift — Brix readings out of spec",
                "action": "Factory recalibration with certified sucrose standards; uncertainty budget updated",
                "cost": 15000,
            },
            {
                "asset_type": "Packaging Line Equipment",
                "failure": "Pouch forming jaw misalignment — seal width below minimum",
                "action": "Realigned forming jaws; replaced worn guide rails; seal integrity validated",
                "cost": 42000,
            },
        ]

        payload = json.dumps({
            "company": company,
            "abbr": abbr,
            "assets": assets,
            "employees": employees,
            "scenarios": repair_scenarios,
            "volume": self.volume,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "span": span,
        })

        script = f"""
import json
from datetime import timedelta, date

payload = json.loads('''{payload}''')
company = payload['company']
abbr = payload['abbr']
assets = payload['assets']
employees = payload['employees']
scenarios = payload['scenarios']
volume = payload['volume']
start = date.fromisoformat(payload['start'])
end = date.fromisoformat(payload['end'])
span = payload['span']

import random as _random_module
rng = _random_module.Random({rng.randint(0, 2**32-1)})

# Get submitted assets only
submitted_assets = []
for asset in assets:
    if frappe.db.exists("Asset", asset):
        doc = frappe.get_doc("Asset", asset)
        if doc.docstatus == 1:
            submitted_assets.append(asset)

if not submitted_assets:
    print('Asset Repairs: no submitted assets found')
    raise SystemExit(0)

records = []
for i in range(min(volume, len(scenarios))):
    scenario = scenarios[i]
    asset = rng.choice(submitted_assets)
    failure_date = start + timedelta(days=rng.randint(0, span))
    completion_date = failure_date + timedelta(days=rng.randint(1, 5))

    # Assign state: completed, in_progress, or new
    status = rng.choices(
        ["completed", "in_progress", "new"],
        weights=[0.30, 0.30, 0.40],
        k=1,
    )[0]

    # Map to ERPNext repair_status values
    status_map = {{
        "completed": "Completed",
        "in_progress": "Pending",
        "new": "Draft",
    }}
    repair_status = status_map[status]

    records.append({{
        "asset": asset,
        "company": company,
        "failure_date": failure_date.isoformat() + " 08:00:00",
        "completion_date": completion_date.isoformat() + " 17:00:00",
        "repair_status": repair_status,
        "description": scenario["failure"],
        "actions_performed": scenario["action"],
        "repair_cost": scenario["cost"] * rng.uniform(0.9, 1.1),
        "cost_center": f"Maintenance - {{abbr}}",
    }})

created = errors = 0
for r in records:
    try:
        ar = frappe.get_doc({{
            'doctype': 'Asset Repair',
            'company': company,
            'asset': r['asset'],
            'failure_date': r['failure_date'],
            'completion_date': r['completion_date'],
            'repair_status': r['repair_status'],
            'description': r['description'],
            'actions_performed': r['actions_performed'],
            'repair_cost': round(r['repair_cost'], 2),
            'cost_center': r['cost_center'],
        }})
        if r['repair_status'] == 'Draft':
            # Keep as draft (docstatus = 0)
            ar.insert(ignore_permissions=True)
        else:
            # Submit for Completed and Pending
            ar.insert(ignore_permissions=True)
            ar.submit()
        created += 1
    except Exception as e:
        print(f'WARN Asset Repair {{r["asset"]}}: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Asset Repairs: created={{created}}, errors={{errors}}')
"""
        self._exec(script)