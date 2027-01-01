"""Tasks for food processing projects."""
from __future__ import annotations
import json
from datetime import timedelta, date
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date


class TaskSeeder(BaseTransactionSeeder):
    label = "Food Tasks"
    priority = 247
    _volume_attr = "tasks"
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

        if not projects:
            return

        # Additional food-specific tasks beyond project blueprints
        additional_tasks = [
            {"subject": "Raw material specification review for new mango variety", "expected_time": 16},
            {"subject": "Kettle temperature profile optimization for ketchup", "expected_time": 24},
            {"subject": "Chip fryer oil degradation study", "expected_time": 20},
            {"subject": "Pouch seal integrity test protocol update", "expected_time": 12},
            {"subject": "Cold room defrost cycle optimization", "expected_time": 16},
            {"subject": "Allergen control plan for shared line", "expected_time": 24},
            {"subject": "Cleaning validation for changeover juice-to-ketchup", "expected_time": 20},
            {"subject": "Microbiological sampling plan revision", "expected_time": 16},
            {"subject": "Traceability mock recall exercise", "expected_time": 8},
            {"subject": "Supplier audit — spice blend vendor", "expected_time": 24},
            {"subject": "Sensory panel training for new panelists", "expected_time": 16},
            {"subject": "Shelf-life study protocol for reduced-sugar juice", "expected_time": 20},
        ]

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        status_weights = {"open": 0.166, "working": 0.166, "pending_review": 0.166, "completed": 0.166, "cancelled": 0.166, "overdue": 0.166}
        payload = json.dumps({
            "company": company,
            "projects": projects,
            "project_plans": project_plans,
            "employees": employees,
            "additional_tasks": additional_tasks,
            "volume": self.volume,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "span": span,
            "rng_seed": rng.randint(0, 2**32 - 1),
            "status_weights": status_weights,
        })

        script = f"""
import json
from datetime import timedelta, date
import random as _random_module

payload = json.loads('''{payload}''')
company = payload['company']
projects = payload['projects']
project_plans = payload['project_plans']
employees = payload['employees']
additional_tasks = payload['additional_tasks']
volume = payload['volume']
start = date.fromisoformat(payload['start'])
end = date.fromisoformat(payload['end'])
span = payload['span']
rng = _random_module.Random(payload['rng_seed'])
status_weights = payload.get('status_weights', {{"open": 0.166, "working": 0.166, "pending_review": 0.166, "completed": 0.166, "cancelled": 0.166, "overdue": 0.166}})

# Get task types
task_types = frappe.get_all("Task Type", pluck="name")
if not task_types:
    task_types = ["Development", "Testing", "Documentation", "Review", "Meeting"]

# Resolve the project docnames — the plan carries the project's docname.
project_by_name = {{}}
for p in project_plans:
    docname = (p.get('docnames') or {{}}).get('project')
    if docname:
        project_by_name[p['name']] = docname
    else:
        found = frappe.db.get_value('Project', {{'project_name': p['name']}}, 'name')
        if found:
            project_by_name[p['name']] = found

records = []

# First, create tasks from project blueprints (using project_plan cache)
for project_name in projects:
    project_docname = project_by_name.get(project_name)
    if not project_docname:
        continue
    plan = next((p for p in project_plans if p['name'] == project_name), None)
    if not plan:
        continue
    # Skip subjects already seeded for this project (the project seeder inserts
    # its own task tree), so this seeder only adds plan tasks not yet present.
    existing = set(
        frappe.get_all('Task', filters={{'project': project_docname}}, pluck='subject')
    )
    project_doc = frappe.get_doc('Project', project_docname)
    department = project_doc.get('department') or ''
    for i, task in enumerate(plan.get('tasks', [])):
        if task['subject'] in existing:
            continue
        exp_start = date.fromisoformat(plan['expected_start_date']) + timedelta(days=i * 14)

        # Assign state: open, working, pending_review, completed, cancelled, or overdue
        status = rng.choices(
            list(status_weights.keys()),
            weights=list(status_weights.values()),
            k=1,
        )[0]

        # Map to ERPNext Task status values
        status_map = {{
            "open": "Open",
            "working": "Working",
            "pending_review": "Pending Review",
            "completed": "Completed",
            "cancelled": "Cancelled",
            "overdue": "Overdue",
        }}
        erpnext_status = status_map[status]

        records.append({{
            "subject": task['subject'],
            "project": project_docname,
            "status": erpnext_status,
            "priority": task.get("priority", "Medium"),
            "exp_start_date": exp_start.isoformat() + " 09:00:00",
            "exp_end_date": (exp_start + timedelta(days=max(1, int(task.get('expected_time', 8) / 8)))).isoformat() + " 17:00:00",
            "expected_time": task.get('expected_time', 8),
            "type": rng.choice(task_types),
            "department": department,
            "company": company,
        }})

# Add additional standalone tasks
for _ in range(max(0, volume - len(records))):
    task = rng.choice(additional_tasks)
    project_name = rng.choice(projects)
    project_docname = project_by_name.get(project_name)
    if not project_docname:
        continue
    exp_start = start + timedelta(days=rng.randint(0, span))

    # Assign state: open, working, pending_review, completed, cancelled, or overdue
    status = rng.choices(
        list(status_weights.keys()),
        weights=list(status_weights.values()),
        k=1,
    )[0]

    # Map to ERPNext Task status values
    status_map = {{
        "open": "Open",
        "working": "Working",
        "pending_review": "Pending Review",
        "completed": "Completed",
        "cancelled": "Cancelled",
        "overdue": "Overdue",
    }}
    erpnext_status = status_map[status]

    records.append({{
        "subject": task["subject"],
        "project": project_docname,
        "status": erpnext_status,
        "priority": rng.choice(["Low", "Medium", "High"]),
        "exp_start_date": exp_start.isoformat() + " 09:00:00",
        "exp_end_date": (exp_start + timedelta(days=rng.randint(2, 14))).isoformat() + " 17:00:00",
        "expected_time": task["expected_time"],
        "type": rng.choice(task_types),
        "department": frappe.db.get_value('Project', project_docname, 'department') or '',
        "company": company,
    }})

created = errors = 0
for r in records:
    try:
        task_doc = frappe.get_doc({{
            'doctype': 'Task',
            'subject': r['subject'],
            'project': r['project'],
            'status': r['status'],
            'priority': r['priority'],
            'exp_start_date': r['exp_start_date'],
            'exp_end_date': r['exp_end_date'],
            'expected_time': r['expected_time'],
            'type': r['type'],
            'department': r['department'],
            'company': company,
        }})
        task_doc.insert(ignore_permissions=True)
        if r['status'] == 'Completed':
            task_doc.status = 'Completed'
            task_doc.completed_on = date.today()
            task_doc.save(ignore_permissions=True)
        elif r['status'] == 'Cancelled':
            task_doc.status = 'Cancelled'
            task_doc.save(ignore_permissions=True)
        created += 1
    except Exception as e:
        print(f'WARN Task {{r["subject"][:40]}}: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Tasks: created={{created}}, errors={{errors}}')
"""
        self._exec(script)