# Scenario 8: Supplier Audit & Ongoing Performance Management

## Business Story
> "Critical supplier audit reveals gaps. Show on-site audit, findings, supplier CAPA, scorecard tracking, and re-audit."

---

## Demo Objective
Demonstrate **supplier quality management** - audit planning, on-site execution, finding classification, supplier corrective actions, performance scorecards, and continuous monitoring with re-audit cycle.

---

## Seeders Required (Execution Order)

| Priority | Seeder File | Type | Purpose |
|----------|-------------|------|---------|
| 235 | Quality Review (Shared) | Transaction | Supplier Audit Plan: SA-PLAN-2024-SEASONING |
| **235** | **Quality Review (Shared)** | **Transaction** | **Supplier Audit: SA-2024-012 (SeasoningCo - On-site)** |
| **232** | **Non Conformance (Shared)** | **Transaction** | **Audit Findings: 2 Critical, 3 Major, 4 Minor NCs** |
| **233** | **Quality Action (Shared)** | **Transaction** | **Supplier CA/PA for each finding** |
| **235** | **Quality Review (Shared)** | **Transaction** | **Supplier Scorecard: Monthly tracking** |
| **235** | **Quality Review (Shared)** | **Transaction** | **Re-Audit: SA-2024-012-RA (Closure verification)** |

---

## Demo Script (Click Path)

### 1. Supplier Audit Plan
```
Quality Review: SA-PLAN-2024-SEASONING
├── Type: Supplier Audit Plan
├── Supplier: SeasoningCo (Critical - Masala Seasoning)
├── Audit Type: On-site (Annual)
├── Scope: HACCP, Allergen, Traceability, Calibration, Training, Facility
├── Audit Team: Supplier Quality Lead (Lead), QA Manager, R&D Technologist
├── Date: 2024-08-12 to 2024-08-14
├── Criteria: Supplier Quality Manual, ISO 22000, FSSC 22000, Allergen Guidance
├── Previous Audit: SA-2023-008 (2 Major, 3 Minor - all closed)
├── Risk Rating: HIGH (Critical material, allergen handling)
├── Status: Submitted
└── DocStatus: Submitted
```

### 2. On-Site Supplier Audit Execution
```
Quality Review: SA-2024-012
├── Type: Supplier Audit (On-site)
├── Supplier: SeasoningCo
├── Audit Plan: SA-PLAN-2024-SEASONING
├── Dates: 2024-08-12 to 2024-08-14
├── Team: Supplier Quality Lead (Lead), QA Manager, R&D Technologist
├── Opening Meeting: 2024-08-12 09:00 - Plant Manager, QA Head
├── Areas Audited:
│   ├── Raw Material Receiving & Storage
│   ├── Production: Blending, Sieving, Packing
│   ├── Allergen Management (Mustard, Celery)
│   ├── HACCP Plan & CCP Monitoring
│   ├── Calibration & Maintenance
│   ├── Personnel Hygiene & Training
│   ├── Pest Control & Facility
│   ├── Traceability & Recall
│   └── Document Control
├── Closing Meeting: 2024-08-14 15:00 - Preliminary findings presented
├── Report Issued: 2024-08-21
├── Findings: 2 Critical, 3 Major, 4 Minor, 3 OFI
├── Overall Rating: CONDITIONAL APPROVAL
├── Status: Completed → Report Issued → CAPA Tracking
└── DocStatus: Submitted
```

### 3. Audit Findings → Non-Conformances
```
Non Conformance: NC-SA-2024-001 (CRITICAL)
├── Source: Supplier Audit SA-2024-012
├── Clause: FSSC 22000 2.5.1 / ISO 22000 8.5.1.3
├── Finding: "Allergen cross-contact: Mustard & non-mustard lines share sieving room. No validated changeover cleaning. Mustard detected (5 ppm) on non-mustard product swabs."
├── Evidence: Swab results, facility layout, changeover procedure
├── Risk: Allergen cross-contact → consumer harm, recall, regulatory
├── Classification: Critical (Food safety - allergen)
├── Root Cause (Supplier):
│   ├── Facility layout constraint (single sieving room)
│   ├── Cleaning validation not performed for allergen changeover
│   └── No dedicated equipment for mustard
├── Supplier CA Required: Yes (15 days)
├── Supplier PA Required: Yes (60 days)

Non Conformance: NC-SA-2024-002 (CRITICAL)
├── Source: Supplier Audit SA-2024-012
├── Clause: ISO 22000 8.5.2 / FSSC 22000 2.4.3
├── Finding: "Traceability gap: Batch records don't link raw material lots to finished goods lots for reworked product. Rework blending loses lot identity."
├── Evidence: Traceability test - 2/5 rework batches untraceable
├── Risk: Inability to recall specific lots
├── Classification: Critical (Traceability failure)
├── Root Cause: Rework procedure doesn't mandate lot tracking
├── Supplier CA Required: Yes (15 days)
├── Supplier PA Required: Yes (60 days)

Non Conformance: NC-SA-2024-003 (MAJOR)
├── Source: Supplier Audit SA-2024-012
├── Clause: ISO 22000 8.5.1.1
├── Finding: "CCP monitoring: Metal detector sensitivity not verified at start of each shift. Records show 3/20 shifts missing verification."
├── Classification: Major (CCP monitoring gap)

Non Conformance: NC-SA-2024-004 (MAJOR)
├── Source: Supplier Audit SA-2024-012
├── Clause: ISO 22000 7.2 / FSSC 22000 2.4.2
├── Finding: "Training: 4/12 blending operators lack allergen awareness training (updated 2024-01)."
├── Classification: Major (Competence gap)

Non Conformance: NC-SA-2024-005 (MAJOR)
├── Source: Supplier Audit SA-2024-012
├── Clause: ISO 22000 8.5.1.3
├── Finding: "Calibration: 3/8 critical instruments overdue (temp probes, checkweigher)."
├── Classification: Major (Calibration program)

Non Conformance: NC-SA-2024-006 to NC-SA-2024-009 (MINOR)
├── Various: Pest control records, document control, maintenance logs, visitor policy
```

### 4. Supplier Corrective & Preventive Actions
```
Quality Action: QA-CA-SA-001 (Allergen - Supplier)
├── Type: Corrective (Supplier)
├── Linked NC: NC-SA-2024-001
├── Supplier: SeasoningCo
├── Target: 2024-08-27 (15 days)
├── Supplier Response (2024-08-25):
│   ├── 1. Immediate: Mustard production moved to dedicated line (Line 3)
│   ├── 2. Non-mustard line deep cleaned & validated (swabs <0.5 ppm)
│   ├── 3. Allergen changeover procedure rewritten with validation
│   └── 4. Visual allergen tags on all equipment
├── Verification: Our QA audit 2024-09-05 - ALL VERIFIED ✅
├── Status: Closed

Quality Action: QA-PA-SA-001 (Allergen Systemic - Supplier)
├── Type: Preventive (Supplier)
├── Target: 2024-10-12 (60 days)
├── Supplier Plan:
│   ├── 1. Capital: Dedicated mustard sieving room (Completion 2024-12)
│   ├── 2. Allergen management system: Digital tracking, alerts
│   ├── 3. Annual allergen validation (swab program)
│   └── 4. Allergen in supplier audit checklist (their suppliers)
├── Our Verification: Re-audit 2024-12-15

Quality Action: QA-CA-SA-002 (Traceability - Supplier)
├── Type: Corrective (Supplier)
├── Linked NC: NC-SA-2024-002
├── Supplier Response:
│   ├── 1. Rework procedure revised: Lot ID carried through rework
│   ├── 2. ERPNext configuration: Rework BOM with lot tracking
│   ├── 3. Traceability test: 5/5 rework batches traced <15 min
├── Verification: Our audit 2024-09-05 - VERIFIED ✅
├── Status: Closed

Quality Action: QA-PA-SA-002 (Traceability Systemic)
├── Type: Preventive (Supplier)
├── Actions:
│   ├── 1. Mock recall quarterly (internal)
│   ├── 2. Traceability KPI: <15 min for any lot
│   └── 3. Annual traceability audit by 3rd party
```

### 5. Supplier Scorecard (Monthly Tracking)
```
Quality Review: SC-SEASONINGCO-2024-08
├── Type: Supplier Scorecard
├── Supplier: SeasoningCo
├── Period: August 2024
├── Metrics:
│   ├── Quality (30%): Incoming QC pass rate 98% (Target 95%) ✅
│   ├── Delivery (25%): On-time 96% (Target 95%) ✅
│   ├── Service (15%): Response time 8h (Target 24h) ✅
│   ├── Audit Status (20%): Conditional - CAPA on track ✅
│   ├── Food Safety (10%): Zero incidents ✅
│   └── Innovation (0%): N/A
├── Overall Score: 94/100 (Grade: A-)
├── Trend: Improving (Jul: 87, Aug: 94)
├── Action Items:
│   ├── CAPA NC-SA-001/002: Verified closed
│   ├── CAPA NC-SA-003/004/005: Due 2024-09-30
│   └── PA NC-SA-001/002: Due 2024-10-12
├── Status: Active
└── DocStatus: Submitted
```

### 6. Re-Audit (Closure Verification)
```
Quality Review: SA-2024-012-RA
├── Type: Supplier Re-Audit
├── Original Audit: SA-2024-012
├── Date: 2024-12-16 to 2024-12-17
├── Scope: Verification of CA/PA for Critical & Major NCs
├── Team: Supplier Quality Lead, QA Manager
├── Results:
│   ├── NC-SA-2024-001 (Allergen): CA Verified ✅, PA In Progress (Room 60%)
│   ├── NC-SA-2024-002 (Traceability): CA Verified ✅, PA Verified ✅
│   ├── NC-SA-2024-003 (CCP): CA Verified ✅, PA Verified ✅
│   ├── NC-SA-2024-004 (Training): CA Verified ✅, PA Verified ✅
│   ├── NC-SA-2024-005 (Calibration): CA Verified ✅, PA Verified ✅
│   └── All Minors: Verified ✅
├── New Findings: 1 OFI (Digital allergen board)
├── Overall Rating: APPROVED
├── Next Audit: 2025-08 (Annual)
├── Status: Completed
└── DocStatus: Submitted
```

---

## Data Requirements

### Master Data
```yaml
# 04_party_master.py:
- SeasoningCo: critical_supplier=1, allergen_risk=mustard, audit_frequency=annual

# 08_operations.py:
- Supplier audit checklists by category
```

### Cache Keys
```python
# 04_party_master.py:
self.ctx.cache_set("supplier_names", ["SeasoningCo"])
self.ctx.cache_set("critical_suppliers", ["SeasoningCo"])
self.ctx.cache_set("supplier_allergen_risk", {"SeasoningCo": "mustard"})

# 11_employees.py:
self.ctx.cache_set("employee_names", [
    "Supplier Quality Lead", "QA Manager", "R&D Technologist",
    "SeasoningCo Plant Manager", "SeasoningCo QA Head"
])

# 20_quality_procedure.py:
self.ctx.cache_set("quality_procedure_names", [
    "Supplier Audit Procedure", "Supplier Scorecard Procedure",
    "Allergen Management Procedure", "Traceability Procedure"
])

# Audit-specific:
self.ctx.cache_set("audit_clauses", [
    "FSSC 22000 2.5.1", "ISO 22000 8.5.1.3", "ISO 22000 8.5.2",
    "FSSC 22000 2.4.3", "ISO 22000 7.2", "FSSC 22000 2.4.2"
])
```

---

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| 1 | Supplier Audit Plan at priority 235 | SA-PLAN-2024-SEASONING |
| 2 | On-site Audit at priority 235 | SA-2024-012 with team, dates, areas |
| 3 | 2 Critical + 3 Major + 4 Minor NCs | NC-SA-2024-001 to 009 |
| 4 | Critical NCs: Allergen + Traceability | NC-SA-001 (allergen), NC-SA-002 (traceability) |
| 5 | Supplier CA/PA with target dates | QA-CA-SA-001/002, QA-PA-SA-001/002 |
| 6 | CA verified by our audit | Verification dates in CA |
| 7 | Supplier Scorecard monthly | SC-SEASONINGCO-2024-08 with metrics |
| 8 | Re-Audit at priority 235 | SA-2024-012-RA |
| 9 | Re-audit verifies CA closure, PA progress | Results show verified/in-progress |
| 10 | DocStatus equal distribution | All docs have mix |

---

## New/Updated Seeders

| Priority | File | Status |
|----------|------|--------|
| 235 | `demostackkit/seeders/02_transactions/235_quality_reviews.py` | **Shared** - Supplier Audit Plan, On-site Audit, Scorecard, Re-Audit types |
| 232 | `demostackkit/seeders/02_transactions/232_non_conformances.py` | **Shared** - Supplier audit source, Critical classification |
| 233 | `demostackkit/seeders/02_transactions/233_quality_actions.py` | **Shared** - Supplier CA/PA, verification tracking |

---

## Unit Tests

```python
def test_scenario_8_supplier_audit():
    """Verify Supplier Audit Plan → On-site → Findings → CA/PA → Scorecard → Re-audit."""
    # 1. Audit Plan for critical supplier (allergen risk)
    # 2. On-site audit with team, areas, closing meeting
    # 3. 9 NCs: 2 Critical (allergen, traceability), 3 Major, 4 Minor
    # 4. Supplier CA/PA with 15/60 day targets
    # 5. Our verification of CA (not just trust supplier)
    # 6. Monthly scorecard with weighted metrics
    # 7. Re-audit verifies CA closed, PA progress
    # 8. Overall rating progression: Conditional → Approved
```

---

## Demo Talking Points

1. **"Critical supplier = critical audit"** - Annual on-site, not desktop
2. **"Allergen is a Critical finding"** - Cross-contact = consumer harm = recall
3. **"We verify, not just trust"** - Our team re-audits CA closure
4. **"Scorecard = ongoing conversation"** - Monthly, not annual surprise
5. **"Re-audit closes the loop"** - PA progress tracked to completion
6. **"Conditional → Approved = partnership"** - Work together to fix, not punish
7. **"Traceability = recall readiness"** - Rework gap fixed in 15 days
8. **"Continuous improvement"** - Scorecard trend: 87 → 95 → target 95+

---

## Traceability Validation Steps

### Forward Traceability (Audit Plan → Re-Audit Closure)
```
1. Supplier Audit Plan: SA-PLAN-2024-SEASONING
   → Supplier: SeasoningCo (Critical - Masala Seasoning, Allergen: Mustard)
   → Audit Type: On-site Annual
   → Scope: HACCP, Allergen, Traceability, Calibration, Training, Facility
   → Team: Supplier Quality Lead, QA Manager, R&D Technologist
   → Date: 2024-08-12 to 2024-08-14
   → Previous Audit: SA-2023-008 (2 Major, 3 Minor - all closed)
   
2. On-Site Audit Execution: SA-2024-012
   → Opening Meeting: 2024-08-12 09:00
   → Areas Audited: 9 areas (Receiving, Production, Allergen, HACCP, Calibration, Training, Pest, Traceability, Docs)
   → Closing Meeting: 2024-08-14 15:00
   → Report Issued: 2024-08-21
   → Findings: 2 Critical, 3 Major, 4 Minor, 3 OFI
   → Overall Rating: CONDITIONAL APPROVAL
   
3. Non-Conformances (9 NCs):
   → NC-SA-2024-001 (Critical): Allergen cross-contact - Mustard detected 5ppm on non-mustard line
   → NC-SA-2024-002 (Critical): Traceability gap - Rework loses lot identity
   → NC-SA-2024-003 (Major): CCP monitoring - Metal detector verification missing 3/20 shifts
   → NC-SA-2024-004 (Major): Training - 4/12 operators lack allergen awareness
   → NC-SA-2024-005 (Major): Calibration - 3/8 instruments overdue
   → NC-SA-2024-006 to 009 (Minor): Pest control, doc control, maintenance, visitor policy
   
4. Supplier CA/PA (15/60 day targets):
   → QA-CA-SA-001: Allergen - Dedicated line, deep clean, validated changeover, visual tags
   → QA-PA-SA-001: Allergen Systemic - Dedicated room (Dec), digital tracking, annual validation
   → QA-CA-SA-002: Traceability - Rework procedure revised, ERPNext lot tracking, test 5/5 PASS
   → QA-PA-SA-002: Traceability Systemic - Mock recall quarterly, KPI <15min, 3rd party audit
   → CA for Majors: CCP verification fixed, training completed, calibration caught up
   
5. Supplier Scorecard (Monthly): SC-SEASONINGCO-2024-08
   → Metrics: Quality 98%, Delivery 96%, Service 8h, Audit Status Conditional, Food Safety 0 incidents
   → Overall: 94/100 (A-) - Trend: Jul 87 → Aug 94
   → Action Items: CAPA tracking with due dates
   
6. Re-Audit: SA-2024-012-RA
   → Date: 2024-12-16 to 2024-12-17
   → Scope: CA/PA verification for Critical & Major NCs
   → Results: All CA Verified ✅, PA In Progress (Allergen room 60%) / Verified ✅
   → New Findings: 1 OFI (Digital allergen board)
   → Overall Rating: APPROVED
   → Next Audit: 2025-08
```

### Backward Traceability (Customer Complaint → Supplier Root Cause)
```
1. Start from hypothetical: "Consumer allergic reaction to mustard in non-mustard product from SeasoningCo"
   → Customer Complaint → Our NC → Trace to SeasoningCo batch
   → Our Incoming QI: Allergen swab on receipt (would catch if tested)
   → Supplier Audit: SA-2024-012 found cross-contact (NC-SA-001)
   → Root Cause (Supplier): Single sieving room, no validated changeover, no dedicated equipment
   → Supplier CA: Mustard moved to Line 3, Line 1-2 deep cleaned, swabs <0.5ppm, validated changeover
   → Our Verification: Re-audit 2024-09-05 - VERIFIED ✅
   → Supplier PA: Dedicated mustard room (Dec 2024), digital allergen management, annual validation
   → Our Re-Audit: SA-2024-012-RA (Dec 2024) - PA progress verified
```

### Mass Balance Verification (Supplier Material Flow)
```
SeasoningCo Supply to Us:
├── Monthly Volume: ~5,000kg Masala Seasoning
├── Incoming QI: 100% tested (Peroxide, Sensory, Allergen swab, Micro)
├── Acceptance Rate: 98% (Scorecard)
└── Rejected Lots: 2% (returned via Supplier Return)

SeasoningCo Internal (from Audit):
├── Mustard Production: ~500kg/month (Line 3 - dedicated post-CA)
├── Non-Mustard Production: ~4,500kg/month (Lines 1,2)
├── Rework Rate: <1% (Post traceability fix)
├── Traceability Test: 5/5 rework batches traced <15min
└── Allergen Swabs: 20/month - all <0.5ppm post-CA

✅ SUPPLIER MASS BALANCE TRACKED VIA SCORECARD & AUDIT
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
✅ Versioning (Procedures, Audit Checklists)
✅ Audit trail: Plan → On-site Audit → Report → NCs → CA/PA → Scorecard → Re-Audit
✅ Evidence attached: Swab results, Facility photos, Training records, Calibration certs, Traceability test logs
✅ Clause references: FSSC 22000 / ISO 22000 for each NC
✅ Verification records: Our team re-audit reports for CA closure
```

### CAPA Traceability
```
NC-SA-2024-001 (Critical - Allergen Cross-Contact)
├── Clause: FSSC 22000 2.5.1 / ISO 22000 8.5.1.3
├── Root Cause: Single sieving room, no validated changeover, no dedicated equipment
├── CA: QA-CA-SA-001 (Target 15 days - Completed 2024-08-25)
│   ├── Mustard → Line 3 (dedicated) ✅
│   ├── Lines 1,2 deep cleaned + validated swabs <0.5ppm ✅
│   ├── Changeover procedure rewritten with validation ✅
│   └── Visual allergen tags on equipment ✅
├── Our Verification: 2024-09-05 audit - ALL VERIFIED ✅
├── PA: QA-PA-SA-001 (Target 60 days - Target 2024-10-12)
│   ├── Capital: Dedicated mustard sieving room (Dec 2024 - 60%) ✅
│   ├── Digital allergen tracking system ✅
│   ├── Annual allergen validation program ✅
│   └── Allergen in their supplier audits ✅
├── Re-Audit Verification: SA-2024-012-RA (Dec 2024)
│   ├── CA: Verified ✅
│   ├── PA: In Progress (Room 60%) ✅
└── Scorecard Tracking: Monthly CAPA status updates
```

### Financial Traceability
```
Cost of Quality (CoQ) - Supplier Quality Management:
├── Appraisal Costs (Our Side):
│   ├── Annual On-site Audit: ₹3,00,000 (Team travel, 3 days)
│   ├── Monthly Scorecard Review: ₹25,000/month = ₹3,00,000/year
│   ├── Re-Audit: ₹1,50,000
│   └── Incoming QC (100% testing): ₹50,000/month = ₹6,00,000/year
├── Supplier Internal Costs (SeasoningCo):
│   ├── CA Implementation: ₹15,00,000 (Line 3 setup, cleaning, validation)
│   ├── PA Implementation: ₹25,00,000 (Dedicated room, digital system)
│   ├── Ongoing: Annual validation ₹5,00,000, Digital system ₹2,00,000/year
│   └── Training: ₹1,00,000
├── External Failure Costs (Avoided):
│   ├── Allergen recall: ₹50,00,000 - ₹5,00,00,000
│   ├── Consumer harm liability: ₹1,00,00,000+
│   ├── Brand damage: ₹10,00,000+
│   └── Regulatory action: ₹25,00,000
├── Our Investment: ~₹13,50,000/year
├── Supplier Investment: ~₹48,00,000 (one-time) + ₹7,00,000/year
└── Risk Avoided: ₹1,85,00,000+
→ Tracked via: Audit expense claims, Scorecard linked to Purchase Orders, Supplier Return docs
```