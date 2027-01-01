"""Quality Meetings with agendas and minutes for food safety reviews."""
from __future__ import annotations
import json
from datetime import timedelta
from demostackkit.seeder.base import BaseTransactionSeeder
from demostackkit.seeder.utils import parse_relative_date


class QualityMeetingSeeder(BaseTransactionSeeder):
    label = "Food Quality Meetings"
    priority = 243
    _volume_attr = "quality_meetings"
    default_volume = 4

    # Equal distribution across all valid ERPNext Quality Meeting statuses
    _QM_STATUS_WEIGHTS = {
        "open_no_minutes": 0.333,   # Open, no minutes
        "open_with_minutes": 0.333, # Open with minutes
        "closed": 0.334,            # Closed
    }

    def validate(self) -> list[str]:
        errs = []
        if not self.ctx.cache_get("quality_review_names"):
            pass
        if not self.ctx.cache_get("quality_action_names"):
            pass
        if not self.ctx.cache_get("employee_names"):
            errs.append("employee_names not in cache — run EmployeeSeeder first")
        return errs

    def run(self) -> None:
        rng = self.ctx.random
        cfg = self.ctx.industry_config.seed
        company = self.ctx.cache_get("company_name", self.ctx.industry_config.company.name)
        reviews = self.ctx.cache_get("quality_review_names", [])
        actions = self.ctx.cache_get("quality_action_names", [])
        employees = self.ctx.cache_get("employee_names", [])

        start = parse_relative_date(cfg.date_range.start)
        end = parse_relative_date(cfg.date_range.end)
        span = max((end - start).days, 1)

        meeting_types = [
            ("Monthly Food Safety Management Review", "Review of quality goals, non-conformances, and corrective actions"),
            ("HACCP Team Meeting", "CCP monitoring review, verification activities, and plan updates"),
            ("Supplier Quality Review", "Incoming material performance, supplier corrective actions, audit results"),
            ("Internal Audit Closing Meeting", "Audit findings, corrective action plans, and follow-up schedule"),
            ("Customer Complaint Review", "Trend analysis, root causes, and preventive measures"),
            ("New Product Quality Gate", "Sensory evaluation, shelf-life data, and launch readiness"),
        ]

        records = []
        status_choices = list(self._QM_STATUS_WEIGHTS.keys())
        status_weights = list(self._QM_STATUS_WEIGHTS.values())

        for i in range(self.volume):
            title, base_agenda = meeting_types[i % len(meeting_types)]
            state = rng.choices(status_choices, weights=status_weights, k=1)[0]

            # Map state to ERPNext Quality Meeting status
            if state == "closed":
                status = "Closed"
                has_minutes = True
            elif state == "open_with_minutes":
                status = "Open"
                has_minutes = True
            else:  # open_no_minutes
                status = "Open"
                has_minutes = False

            date_val = start + timedelta(days=rng.randint(0, span))

            agenda_items = [
                "Review of previous meeting action items",
                base_agenda,
                "Key performance indicators and trends",
                "Non-conformance and corrective action status",
                "Upcoming audits and regulatory requirements",
                "Training and competency updates",
            ]

            minute_items = []
            if has_minutes:
                minute_items = [
                    {"document_type": "Quality Review", "document_name": rng.choice(reviews) if reviews else "",
                     "minute": "Reviewed and accepted. No further action required."},
                    {"document_type": "Quality Action", "document_name": rng.choice(actions) if actions else "",
                     "minute": "Corrective action verified effective. Status updated to Completed."},
                    {"document_type": "Quality Review", "document_name": rng.choice(reviews) if reviews else "",
                     "minute": "Trend identified. Preventive action initiated per Quality Action QA-001."},
                ]

            records.append({
                "title": title,
                "status": status,
                "date": date_val.isoformat(),
                "agenda": agenda_items,
                "minutes": minute_items,
            })

        payload = json.dumps(records)
        script = f"""
import json

records = json.loads('''{payload}''')
company = '{company}'

created = errors = 0
for r in records:
    try:
        qm = frappe.get_doc({{
            'doctype': 'Quality Meeting',
            'company': company,
            'title': r['title'],
            'status': r['status'],
        }})

        for agenda in r['agenda']:
            qm.append('agenda', {{'agenda': agenda}})

        for minute in r['minutes']:
            if minute.get('document_name'):
                qm.append('minutes', {{
                    'document_type': minute['document_type'],
                    'document_name': minute['document_name'],
                    'minute': minute['minute'],
                }})

        qm.insert(ignore_permissions=True)
        if r['status'] == 'Closed':
            qm.submit()
        created += 1
    except Exception as e:
        print(f'WARN Quality Meeting {{r["title"]}}: {{e}}')
        errors += 1

frappe.db.commit()
print(f'Quality Meetings: created={{created}}, errors={{errors}}')
"""
        self._exec(script)