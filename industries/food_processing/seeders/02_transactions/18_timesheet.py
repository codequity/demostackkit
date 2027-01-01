"""Timesheets for food processing project work."""
from __future__ import annotations
import json
from datetime import timedelta, date
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date

class TimesheetSeeder(BaseTransactionSeeder):
    label = "Food Timesheets"
    priority = 248
    _volume_attr = "timesheets"
    default_volume = 20

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("project_names"):
            errs.append("project_names not in cache — run ProjectSeeder first")
        if not self.ctx.cache_get("employee_names"):
            errs.append("employee_names not in cache — run EmployeeSeeder first")
        return errs

    def run(self) -> None:
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        projects = self.ctx.cache_get("project_names", [])
        employees = self.ctx.cache_get("employee_names", [])
        project_plans = self.ctx.cache_get("project_plan", [])

        if not projects or not employees:
            return

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        status_weights = {"draft": 0.333, "submitted": 0.333, "cancelled": 0.334}
        # Pass all data needed to the generated script
        # The script will do all frappe queries inside the container
        payload = json.dumps({
            "company": company,
            "project_plans": project_plans,
            "employees": employees,
            "activity_types": [
                "Production", "Quality Control", "Maintenance", "R&D",
                "Documentation", "Training", "Meeting", "Audit"
            ],
            "volume": self.volume,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "span": span,
            "rng_seed": rng.randint(0, 2**32 - 1),
            "status_weights": status_weights,
        })

        script = f"""
import json
from datetime import timedelta, date, datetime, time
import random as _random_module

payload = json.loads('''{payload}''')
company = payload['company']
project_plans = payload['project_plans']
employees = payload['employees']
activity_types = payload['activity_types']
volume = payload['volume']
start = date.fromisoformat(payload['start'])
end = date.fromisoformat(payload['end'])
span = payload['span']
rng = _random_module.Random(payload['rng_seed'])
status_weights = payload.get('status_weights', {{"draft": 0.333, "submitted": 0.333, "cancelled": 0.334}})

# Build project docname lookup from project_plans
project_docnames = []
for p in project_plans:
    docname = (p.get('docnames') or {{}}).get('project')
    if docname:
        project_docnames.append(docname)
    else:
        found = frappe.db.get_value('Project', {{'project_name': p['name']}}, 'name')
        if found:
            project_docnames.append(found)

# Pre-fetch task names for these projects
task_names = []
for docname in project_docnames:
    task_names.extend(frappe.get_all("Task", filters={{"project": docname}}, pluck="name"))

# Pre-fetch employee details
employee_details = {{}}
for emp in employees:
    try:
        emp_doc = frappe.get_doc("Employee", emp)
        employee_details[emp] = {{
            "employee_name": emp_doc.employee_name,
            "department": emp_doc.department,
        }}
    except Exception:
        employee_details[emp] = {{
            "employee_name": emp,
            "department": "",
        }}

# Activity types from DB if available
activity_types_raw = frappe.get_all("Activity Type", pluck="name")
if activity_types_raw:
    activity_types = activity_types_raw

records = []
for _ in range(volume):
    employee = rng.choice(employees)
    ed = employee_details[employee]
    emp_name = ed['employee_name']
    department = ed['department']

    # Timesheet period (weekly)
    week_start = start + timedelta(days=rng.randint(0, max(0, span - 7)))
    week_end = week_start + timedelta(days=6)

    time_logs = []
    total_hours = 0

    # Create 3-5 time log entries per timesheet
    for _ in range(rng.randint(3, 5)):
        log_date = week_start + timedelta(days=rng.randint(0, 6))
        # Skip weekends
        if log_date.weekday() >= 5:
            continue

        from_time = datetime.combine(log_date, time(9, 0))
        to_time = datetime.combine(log_date, time(rng.randint(13, 18), rng.choice([0, 30])))
        hours = round((to_time - from_time).total_seconds() / 3600, 1)

        if hours <= 0:
            hours = 1.0

        activity = rng.choice(activity_types)
        project = rng.choice(project_docnames)
        task = rng.choice(task_names) if task_names else ''

        time_logs.append({{
            "activity_type": activity,
            "from_time": from_time.isoformat(),
            "to_time": to_time.isoformat(),
            "hours": hours,
            "project": project,
            "task": task,
            "description": f"{{activity}} work on {{project}}",
            "is_billable": rng.random() < 0.3,
        }})
        total_hours += hours

    if not time_logs:
        continue

    # Assign state: draft, submitted, or cancelled
    status = rng.choices(
        list(status_weights.keys()),
        weights=list(status_weights.values()),
        k=1,
    )[0]

    records.append({{
        "employee": employee,
        "employee_name": emp_name,
        "company": company,
        "start_date": week_start.isoformat(),
        "end_date": week_end.isoformat(),
        "time_logs": time_logs,
        "total_hours": round(total_hours, 1),
        "status": status,
    }})

created = errors = 0
for r in records:
    try:
        ts = frappe.get_doc({{
            'doctype': 'Timesheet',
            'company': company,
            'employee': r['employee'],
            'employee_name': r['employee_name'],
            'start_date': r['start_date'],
            'end_date': r['end_date'],
        }})

        for log in r['time_logs']:
            ts.append('time_logs', {{
                'activity_type': log['activity_type'],
                'from_time': log['from_time'],
                'to_time': log['to_time'],
                'hours': log['hours'],
                'project': log['project'],
                'task': log['task'] or '',
                'description': log['description'],
                'is_billable': log['is_billable'],
            }})

        status = r.get('status', 'submitted')
        if status == 'draft':
            # Keep as draft (docstatus = 0)
            ts.insert(ignore_permissions=True)
        elif status == 'submitted':
            ts.insert(ignore_permissions=True)
            ts.submit()
        elif status == 'cancelled':
            ts.insert(ignore_permissions=True)
            ts.submit()
            ts.cancel()
        created += 1
    except Exception as e:
        print(f'WARN Timesheet {{r["employee"]}}: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Timesheets: created={{created}}, errors={{errors}}')
"""
        self._exec(script)