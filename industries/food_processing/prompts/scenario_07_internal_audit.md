# Scenario 7: Internal Audit Finding & Systemic Improvement

## Business Story
> "Internal audit finds calibration gaps. Show audit → findings → root cause → CAPA → follow-up audit closure."

---

## Demo Objective
Demonstrate **internal audit management** - planned audit, findings classification, root cause analysis, corrective/preventive actions, effectiveness verification, and follow-up audit closure.

---

## Seeders Required (Execution Order)

| Priority | Seeder File | Type | Purpose |
|----------|-------------|------|---------|
| 235 | Quality Review (Shared) | Transaction | Audit Plan: QMR-AUDIT-PLAN-2024-H1 |
| **235** | **Quality Review (Shared)** | **Transaction** | **Internal Audit: IA-2024-003 (Quality System Audit)** |
| **232** | **Non Conformance (Shared)** | **Transaction** | **Audit Findings: 3 Major, 2 Minor NCs** |
| **233** | **Quality Action (Shared)** | **Transaction** | **CA/PA for each finding** |
| **235** | **Quality Review (Shared)** | **Transaction** | **Follow-up Audit: IA-2024-003-FU (Closure Verification)** |

---

## Demo Script (Click Path)

### 1. Audit Plan & Execution
```
Quality Review: QMR-AUDIT-PLAN-2024-H1
├── Type: Audit Plan
├── Scope: Quality Management System (ISO 22000 / FSSC 22000)
├── Areas: Calibration, Document Control, Training, Supplier Quality, HACCP
├── Auditors: Lead Auditor (External), QA Manager (Internal), Production Supv
├── Schedule: 2024-07-15 to 2024-07-19
├── Criteria: ISO 22000:2018, FSSC 22000 v5.1, Internal Procedures
├── Status: Submitted
└── DocStatus: Submitted
```

### 2. Internal Audit Execution
```
Quality Review: IA-2024-003
├── Type: Internal Audit
├── Audit Plan: QMR-AUDIT-PLAN-2024-H1
├── Date: 2024-07-15 to 2024-07-19
├── Lead Auditor: External Consultant (ISO 22000 Lead Auditor)
├── Team: QA Manager, Production Supervisor
├── Scope: Full QMS - Calibration, Docs, Training, Suppliers, HACCP
├── Findings Summary: 3 Major, 2 Minor, 4 OFI (Opportunity for Improvement)
├── Status: Completed → Report Issued → CAPA Tracking → Follow-up Scheduled
└── DocStatus: Submitted
```

### 3. Audit Findings → Non-Conformances
```
Non Conformance: NC-2024-IA-001 (MAJOR)
├── Source: Internal Audit IA-2024-003
├── Clause: ISO 22000 8.5.1.3 / FSSC 22000 2.5.1
├── Finding: "Calibration program: 12/45 critical instruments overdue (>30 days). No escalation for overdue calibration. Temperature probes on fryers #3, #7 overdue 45 days."
├── Evidence: Calibration schedule vs. actual completion report
├── Risk: Product safety (under-processed), regulatory non-compliance
├── Classification: Major (Systemic failure)
├── Root Cause (5-Why):
│   ├── 1. Why overdue? → Calibration vendor delayed
│   ├── 2. Why no backup? → Single vendor, no SLA penalties
│   ├── 3. Why no tracking? → Spreadsheet-based, no alerts
│   ├── 4. Why no escalation? → No defined escalation matrix
│   └── 5. Why? → Calibration procedure QP-012 lacks overdue protocol
├── Corrective Action: QA-CA-IA-001
└── Preventive Action: QA-PA-IA-001

Non Conformance: NC-2024-IA-002 (MAJOR)
├── Source: Internal Audit IA-2024-003
├── Clause: ISO 22000 7.2 / FSSC 22000 2.4.2
├── Finding: "Competence records: 8/25 operators on Frying line lack documented training for new HACCP plan v3.2 (effective 2024-01-15). Training matrix not updated."
├── Evidence: Training matrix vs. HACCP plan effective date
├── Risk: Untrained operators on CCP monitoring
├── Classification: Major (Food safety risk)
├── Root Cause: Training matrix update not linked to document control
├── Corrective Action: QA-CA-IA-002
└── Preventive Action: QA-PA-IA-002

Non Conformance: NC-2024-IA-003 (MAJOR)
├── Source: Internal Audit IA-2024-003
├── Clause: ISO 22000 8.4.2 / FSSC 22000 2.4.4
├── Finding: "Supplier approval: 3/12 critical raw material suppliers lack current audit (2 expired >2 years, 1 never audited). Supplier risk assessment not updated for 2024."
├── Evidence: Approved Supplier List vs. audit dates
├── Risk: Unverified supplier controls on critical materials
├── Classification: Major (Supply chain risk)
├── Root Cause: Supplier audit schedule not in QMS calendar
├── Corrective Action: QA-CA-IA-003
└── Preventive Action: QA-PA-IA-003

Non Conformance: NC-2024-IA-004 (MINOR)
├── Source: Internal Audit IA-2024-003
├── Clause: ISO 22000 7.5.3
├── Finding: "Document control: 5 procedures reference superseded form numbers. Form QF-014 rev 2 in use, rev 3 approved 2024-03-01."
├── Classification: Minor (Isolated)

Non Conformance: NC-2024-IA-005 (MINOR)
├── Source: Internal Audit IA-2024-003
├── Clause: ISO 22000 8.5.2
├── Finding: "Traceability test: Batch CHP-2024-008 took 47 min to trace (target <30 min). RM lot linking incomplete in 2/5 BOM levels."
├── Classification: Minor (Process efficiency)
```

### 4. Corrective & Preventive Actions
```
Quality Action: QA-CA-IA-001 (Calibration)
├── Type: Corrective
├── Linked NC: NC-2024-IA-001
├── Actions:
│   ├── 1. Immediate: Calibrate 12 overdue instruments (Completed 2024-07-22)
│   ├── 2. Vendor: Issue formal notice, invoke SLA penalties
│   ├── 3. Backup: Qualify secondary calibration vendor (Completed 2024-08-15)
│   └── 4. Verification: All 45 instruments current as of 2024-08-20
├── Target Date: 2024-08-20
├── Status: Completed
└── DocStatus: Submitted

Quality Action: QA-PA-IA-001 (Calibration Systemic)
├── Type: Preventive
├── Linked NC: NC-2024-IA-001
├── Actions:
│   ├── 1. ERPNext Calibration Module: Asset + Maintenance schedules with alerts
│   ├── 2. Escalation Matrix: 7d→Supervisor, 14d→Manager, 30d→Plant Manager
│   ├── 3. Procedure QP-012 rev 4: Overdue protocol, vendor management
│   ├── 4. KPI: Calibration compliance % (Target 100%)
│   └── 5. Internal audit: Calibration specific check added to annual plan
├── Target Date: 2024-10-31
├── Status: In Progress
└── DocStatus: Submitted

Quality Action: QA-CA-IA-002 (Training)
├── Type: Corrective
├── Actions:
│   ├── 1. Emergency training for 8 operators (Completed 2024-07-25)
│   ├── 2. Competence assessment passed for all 8
│   └── 3. Training matrix updated to HACCP v3.2
├── Target Date: 2024-07-25
└── Status: Completed

Quality Action: QA-PA-IA-002 (Training Systemic)
├── Type: Preventive
├── Actions:
│   ├── 1. Document Control → Training Matrix auto-link (ERPNext workflow)
│   ├── 2. HACCP revision triggers training needs analysis
│   └── 3. Annual training plan locked by 2024-11-30
├── Target Date: 2024-12-31
└── Status: In Progress

Quality Action: QA-CA-IA-003 (Supplier Audit)
├── Type: Corrective
├── Actions:
│   ├── 1. Audits scheduled for 3 suppliers (Completed 2024-09-15)
│   ├── 2. 2 suppliers: Approved with conditions
│   ├── 3. 1 supplier: Removed from ASL, alternate qualified
│   └── 4. Risk assessments updated for all 12
├── Target Date: 2024-09-15
└── Status: Completed

Quality Action: QA-PA-IA-003 (Supplier Systemic)
├── Type: Preventive
├── Actions:
│   ├── 1. Supplier audit calendar in ERPNext with auto-reminders
│   ├── 2. Annual risk review mandatory (Q1 each year)
│   ├── 3. Supplier scorecard: Audit status, NCs, delivery, quality
│   └── 4. Critical suppliers: On-site audit min annually
├── Target Date: 2025-01-31
└── Status: In Progress
```

### 5. Follow-Up Audit (Closure Verification)
```
Quality Review: IA-2024-003-FU
├── Type: Follow-up Audit
├── Original Audit: IA-2024-003
├── Date: 2024-11-15 to 2024-11-19
├── Scope: Verification of CA/PA for NC-2024-IA-001/002/003/004/005
├── Lead Auditor: QA Manager (Internal)
├── Results:
│   ├── NC-2024-IA-001: CA Verified ✅, PA In Progress (ERPNext module 80%)
│   ├── NC-2024-IA-002: CA Verified ✅, PA In Progress (Workflow 60%)
│   ├── NC-2024-IA-003: CA Verified ✅, PA In Progress (Scorecard 70%)
│   ├── NC-2024-IA-004: CA Verified ✅ (Forms updated)
│   └── NC-2024-IA-005: CA Verified ✅ (Traceability 22 min avg)
├── New Findings: 1 Minor (Calibration vendor SLA not yet signed)
├── Overall: MAJOR NCs CLOSED, PA on track
├── Next Follow-up: 2025-02-15 (PA completion verification)
├── Status: Completed
└── DocStatus: Submitted
```

---

## Data Requirements

### Master Data
```yaml
# 08_operations.py - Instruments for calibration:
- Fryer #3 Temp Probe, Fryer #7 Temp Probe, Metal Detector, Checkweigher, etc.

# 11_employees.py:
- Operators on Frying line (25 names)
- Training matrix linking

# 04_party_master.py:
- 12 Critical raw material suppliers
```

### Cache Keys
```python
# 11_employees.py:
self.ctx.cache_set("employee_names", [
    "External Lead Auditor", "QA Manager", "Production Supervisor",
    "Frying Operator 1-25", "Calibration Technician", "Training Coordinator",
    "Supplier Quality Engineer"
])

# 20_quality_procedure.py:
self.ctx.cache_set("quality_procedure_names", [
    "Internal Audit Procedure", "Calibration Procedure QP-012",
    "Training Procedure", "Supplier Audit Procedure",
    "Document Control Procedure", "HACCP Plan v3.2"
])

# Audit-specific:
self.ctx.cache_set("audit_clauses", [
    "ISO 22000 7.2", "ISO 22000 7.5.3", "ISO 22000 8.4.2", "ISO 22000 8.5.1.3",
    "FSSC 22000 2.4.2", "FSSC 22000 2.4.4", "FSSC 22000 2.5.1"
])
```

---

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| 1 | Audit Plan at priority 235 | QMR-AUDIT-PLAN-2024-H1 |
| 2 | Internal Audit at priority 235 | IA-2024-003 with findings summary |
| 3 | 3 Major + 2 Minor NCs from audit | NC-2024-IA-001 to 005 |
| 4 | Each NC has clause reference | ISO 22000 / FSSC 22000 clauses |
| 5 | Root cause (5-Why) on Major NCs | NC-2024-IA-001/002/003 |
| 6 | CA + PA for each Major NC | QA-CA-IA-001/002/003 + QA-PA-IA-001/002/003 |
| 7 | CA verified, PA in progress | Follow-up audit results |
| 8 | Follow-up Audit at priority 235 | IA-2024-003-FU |
| 9 | Minor NCs closed | NC-004, NC-005 verified |
| 10 | DocStatus equal distribution | All docs have mix |

---

## New/Updated Seeders

| Priority | File | Status |
|----------|------|--------|
| 235 | `demostackkit/seeders/02_transactions/235_quality_reviews.py` | **Shared** - Audit Plan, Internal Audit, Follow-up Audit types |
| 232 | `demostackkit/seeders/02_transactions/232_non_conformances.py` | **Shared** - Audit finding source, clause fields |
| 233 | `demostackkit/seeders/02_transactions/233_quality_actions.py` | **Shared** - CA/PA linked to audit NCs |

---

## Unit Tests

```python
def test_scenario_7_internal_audit():
    """Verify Audit → Findings (Major/Minor) → CA/PA → Follow-up closure."""
    # 1. Audit Plan created with scope, criteria, schedule
    # 2. Internal Audit executed with findings summary (3 Maj, 2 Min, 4 OFI)
    # 3. 5 NCs created with ISO/FSSC clause references
    # 4. Major NCs have 5-Why root cause
    # 5. Each Major NC has CA + PA
    # 6. Follow-up Audit verifies CA closure, PA progress
    # 7. New minor finding in follow-up
    # 8. All Major NCs closed, PA on track
```

---

## Demo Talking Points

1. **"Audit is a gift"** - Finds systemic issues before regulator/customer
2. **"Major = systemic, Minor = isolated"** - Classification drives urgency
3. **"5-Why on every Major"** - Not symptoms, root causes
4. **"CA fixes now, PA prevents recurrence"** - Two distinct tracks
5. **"Follow-up audit = verification"** - Not "trust but verify", "verify then trust"
6. **"ISO 22000 / FSSC 22000 alignment"** - Every finding mapped to clause
7. **"KPIs from audit"** - Calibration compliance %, training completion, audit schedule adherence
8. **"Continuous improvement cycle"** - Plan → Audit → Act → Follow-up → Plan

---

## Traceability Validation Steps

### Forward Traceability (Audit Plan → Closure)
```
1. Audit Plan: QMR-AUDIT-PLAN-2024-H1
   → Scope: QMS (ISO 22000 / FSSC 22000)
   → Criteria: ISO 22000:2018, FSSC 22000 v5.1, Internal Procedures
   → Schedule: 2024-07-15 to 2024-07-19
   → Team: External Lead Auditor, QA Manager, Production Supervisor
   
2. Internal Audit Execution: IA-2024-003
   → Audit Plan: QMR-AUDIT-PLAN-2024-H1
   → Areas: Calibration, Document Control, Training, Supplier Quality, HACCP
   → Findings: 3 Major, 2 Minor, 4 OFI
   → Report Issued: 2024-07-26
   
3. Non-Conformances (5 NCs from Audit):
   → NC-2024-IA-001 (Major): Calibration - 12/45 instruments overdue
   → NC-2024-IA-002 (Major): Training - 8/25 operators lack HACCP v3.2 training
   → NC-2024-IA-003 (Major): Supplier Audit - 3/12 critical suppliers not audited
   → NC-2024-IA-004 (Minor): Document Control - 5 procedures reference superseded forms
   → NC-2024-IA-005 (Minor): Traceability - 47 min vs 30 min target
   
4. Corrective Actions (CA) - Immediate Fixes:
   → QA-CA-IA-001: Calibrate 12 overdue, qualify backup vendor, verification complete
   → QA-CA-IA-002: Emergency training for 8 operators, matrix updated
   → QA-CA-IA-003: Audits scheduled for 3 suppliers, 1 removed from ASL
   → QA-CA-IA-004: Forms updated to current revision
   → QA-CA-IA-005: Traceability test now 22 min avg
   
5. Preventive Actions (PA) - Systemic Fixes:
   → QA-PA-IA-001: ERPNext Calibration Module with alerts, escalation matrix
   → QA-PA-IA-002: Doc Control → Training Matrix auto-link, annual plan
   → QA-PA-IA-003: Supplier audit calendar in ERPNext, scorecard, annual risk review
   
6. Follow-Up Audit: IA-2024-003-FU
   → Verification: All CA verified ✅, PA In Progress
   → New Finding: 1 Minor (Vendor SLA not signed)
   → Next Follow-up: 2025-02-15
```

### Backward Traceability (Finding → Root Cause → Systemic Fix)
```
1. Start from Follow-Up Audit Result: "PA for Calibration 80% complete"
   → QA-PA-IA-001 (Calibration Systemic)
   → Root Cause from NC-2024-IA-001 (5-Why):
       1. Why overdue? → Vendor delayed
       2. Why no backup? → Single vendor, no SLA penalties
       3. Why no tracking? → Spreadsheet, no alerts
       4. Why no escalation? → No escalation matrix
       5. Why? → Procedure QP-012 lacks overdue protocol
   → PA Actions Address Each Why:
       → ERPNext Module replaces spreadsheet (Why 3)
       → Escalation Matrix (Why 4)
       → QP-012 rev 4 adds overdue protocol (Why 5)
       → Backup vendor qualified (Why 2)
       → SLA penalties in vendor contract (Why 1)
   → Audit Finding: IA-2024-003, Clause ISO 22000 8.5.1.3
```

### Mass Balance Verification (Not Applicable - QMS Process)
```
Audit Resource Investment:
├── Audit Plan & Execution: 5 auditors × 5 days = 25 auditor-days
├── External Lead Auditor: ₹2,50,000
├── Internal Team Time: 3 × 5 days = 15 person-days
├── Follow-Up Audit: 2 auditors × 5 days = 10 auditor-days
└── Total Audit Cost: ~₹5,00,000

CAPA Implementation Costs:
├── Calibration (CA): 12 instruments × ₹5,000 = ₹60,000
├── Backup Vendor Qualification: ₹1,00,000
├── ERPNext Calibration Module: ₹3,00,000
├── Training (CA): 8 operators × ₹10,000 = ₹80,000
├── Training System (PA): Workflow development = ₹2,00,000
├── Supplier Audits (CA): 3 × ₹1,50,000 = ₹4,50,000
├── Supplier System (PA): Scorecard + Calendar = ₹1,50,000
├── Document Updates (CA): ₹50,000
├── Traceability Improvement (CA): ₹1,00,000
└── Total CAPA Cost: ~₹14,90,000

Risk Reduction Value:
├── Regulatory non-compliance risk: ₹50,00,000+
├── Product recall risk (calibration): ₹1,00,00,000+
├── Customer audit failure: ₹25,00,000+
└── ROI: (Risk Reduction - CAPA Cost) / CAPA Cost > 10x
```

### Audit Trail Verification
```
Every document has:
✅ Creation timestamp (automatic)
✅ Modified timestamp (automatic)
✅ Owner/User (who created)
✅ DocStatus (Draft/Submitted/Cancelled)
✅ Amendment history (if amended)
✅ Print history (who printed when)
✅ Versioning (Procedures: QP-012 rev 2→3→4)
✅ Audit trail: Plan → Audit → Findings → NCs → CA/PA → Follow-up
✅ Evidence attached: Calibration reports, Training records, Supplier audit reports
✅ Clause references: ISO 22000 / FSSC 22000 for each NC
```

### CAPA Traceability
```
NC-2024-IA-001 (Calibration - Major)
├── Clause: ISO 22000 8.5.1.3 / FSSC 22000 2.5.1
├── Root Cause (5-Why): Spreadsheet → No alerts → No escalation → No backup → Procedure gap
├── CA: QA-CA-IA-001 (Completed 2024-08-20)
│   ├── Calibrate 12 overdue ✅
│   ├── Qualify backup vendor ✅
│   ├── Invoke SLA penalties ✅
│   └── All 45 current ✅
├── PA: QA-PA-IA-001 (Target 2024-10-31, In Progress)
│   ├── ERPNext Calibration Module (80%) ✅
│   ├── Escalation Matrix (7d/14d/30d) ✅
│   ├── QP-012 rev 4 (Overdue protocol) ✅
│   ├── KPI: Calibration compliance % ✅
│   └── Internal audit: Calibration check added ✅
└── Follow-Up Verification: IA-2024-003-FU (CA ✅, PA 80%)
```

### Financial Traceability
```
Cost of Quality (CoQ) - Internal Audit Program:
├── Appraisal Costs:
│   ├── Internal Audit Program: ₹5,00,000/year
│   ├── Surveillance Audits (FSSC): ₹3,00,000/year
│   └── Management Reviews: ₹1,00,000/year
├── Internal Failure Costs (Found by Audit):
│   ├── Calibration backlog: ₹60,000 (recalibration)
│   ├── Training gaps: ₹80,000 (emergency training)
│   ├── Supplier audits: ₹4,50,000 (3 audits)
│   ├── Document updates: ₹50,000
│   └── Traceability improvement: ₹1,00,000
├── Prevention Costs (PA Implementation):
│   ├── ERPNext Calibration Module: ₹3,00,000
│   ├── Training Workflow: ₹2,00,000
│   ├── Supplier Scorecard System: ₹1,50,000
│   └── Procedure Updates: ₹50,000
├── External Failure Costs (Avoided):
│   ├── FSSC 22000 suspension risk: ₹1,00,00,000+
│   ├── Customer audit failure: ₹25,00,000
│   ├── Product recall (calibration): ₹1,00,00,000+
│   └── Regulatory penalty: ₹50,00,000
└── Total CoQ (Investment): ~₹21,40,000 vs Risk Avoided: ₹2,75,00,000+
→ Tracked via: Expense Claims linked to each NC/CA/PA, Project Accounting for ERPNext modules
```