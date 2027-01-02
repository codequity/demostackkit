# Scenario 4: Customer Complaint → Root Cause → Preventive Action

## Business Story
> "Customer reports off-flavor in Potato Chips batch. Show end-to-end complaint handling, root cause analysis, and systemic prevention."

---

## Demo Objective
Demonstrate **customer-driven quality improvement** - complaint receipt, investigation, 8D/5-Why root cause, corrective action, preventive action, and effectiveness verification across multiple batches.

---

## Seeders Required (Execution Order)

| Priority | Seeder File | Type | Purpose |
|----------|-------------|------|---------|
| 220 | Production (Work Orders) | Transaction | WOs for batches CHP-2024-015, CHP-2024-016, CHP-2024-017 |
| 221 | Sales Invoices | Transaction | SIs shipped to customer "FreshMart Retail" |
| **234** | **Customer Feedback (Shared)** | **Transaction** | **Feedback: "Off-flavor detected in Potato Chips 50g - batch CHP-2024-015" (Complaint)** |
| **232** | **Non Conformance (Shared)** | **Transaction** | **NC: "Customer complaint - off-flavor in batch CHP-2024-015"** |
| **233** | **Quality Action - Corrective (Shared)** | **Transaction** | **CA: "Recall batch CHP-2024-015; investigate seasoning supplier"** |
| **233** | **Quality Action - Preventive (Shared)** | **Transaction** | **PA: "Added sensory panel checkpoint; supplier audit schedule"** |
| 230 | Outgoing QC (Shared) | Transaction | Subsequent batches PASSED with new sensory check |
| **235** | **Quality Review (Shared)** | **Transaction** | **Management Review: CAPA effectiveness verified** |

---

## Demo Script (Click Path)

### 1. Customer Complaint Received
```
Customer Feedback: CFB-2024-015
├── Type: Complaint
├── Customer: FreshMart Retail
├── Contact: Quality Manager (FreshMart)
├── Product: Potato Chips 50g
├── Batch: CHP-2024-015
├── Invoice: SINV-2024-015
├── Date: 2024-03-15
├── Description: "Multiple consumer reports of rancid/off-flavor in Potato Chips 50g batch CHP-2024-015. Approximately 12 consumer complaints received. Requesting investigation and corrective action."
├── Severity: Major
├── Status: Open → Under Investigation → Resolved → Closed
├── DocStatus: Submitted
```

### 2. Non-Conformance from Complaint
```
Non Conformance: NC-2024-015
├── Subject: "Customer complaint - off-flavor in batch CHP-2024-015"
├── Type: Customer Complaint
├── Severity: Major
├── Status: Open → Under Investigation → Root Cause Identified → Corrective Action → Verified → Closed
├── Source: Customer Feedback CFB-2024-015
├── Process Owner: Quality Manager
├── Details: "Customer FreshMart reports off-flavor in Potato Chips 50g batch CHP-2024-015 (Delivered via SINV-2024-015). 12 consumer complaints. Batch distributed to 15 retail locations. Immediate recall initiated for remaining stock."
├── Affected Batches: CHP-2024-015, CHP-2024-016, CHP-2024-017 (same seasoning lot)
├── Root Cause Analysis (5-Why):
│   ├── 1. Why off-flavor? → Oxidized seasoning blend detected
│   ├── 2. Why oxidized? → Seasoning lot SEAS-2024-008 exceeded peroxide value
│   ├── 3. Why high peroxide? → Supplier stored seasoning at 30°C+ for 2 weeks
│   ├── 4. Why improper storage? → Supplier warehouse AC failure not monitored
│   └── 5. Why no monitoring? → No temperature mapping/alerts in supplier QA agreement
├── DocStatus: Submitted
```

### 3. Corrective Action - Immediate Containment
```
Quality Action: QA-CA-2024-015
├── Type: Corrective
├── Linked NC: NC-2024-015
├── Responsible: Quality Manager
├── Target Date: 2024-03-22 (7 days)
├── Actions:
│   ├── 1. Recall batch CHP-2024-015 from all 15 locations (Completed 2024-03-17)
│   ├── 2. Quarantine batches CHP-2024-016, CHP-2024-017 (same seasoning lot)
│   ├── 3. Sensory evaluation of quarantined batches: CHP-2024-016 FAIL, CHP-2024-017 PASS
│   ├── 4. Return seasoning lot SEAS-2024-008 to supplier (Supplier Return: PR-2024-008)
│   ├── 5. Rework CHP-2024-017 with fresh seasoning (New batch CHP-2024-017-R)
│   └── 6. Customer communication & credit note (CN-2024-015)
├── Verification: Outgoing QC on CHP-2024-017-R PASSED sensory + chemical
├── Status: Completed
└── DocStatus: Submitted
```

### 4. Preventive Action - Systemic Fix
```
Quality Action: QA-PA-2024-015
├── Type: Preventive
├── Linked NC: NC-2024-015
├── Responsible: Quality Manager / Procurement Lead
├── Target Date: 2024-05-15 (60 days)
├── Actions:
│   ├── 1. Added Sensory Panel checkpoint at Incoming QC for all seasoning (QC Template updated)
│   ├── 2. Supplier audit of SeasoningCo scheduled (Audit: SA-2024-012)
│   ├── 3. Updated Supplier Quality Agreement: Temperature mapping + IoT monitoring required
│   ├── 4. Peroxide value limit added to raw material spec (≤5 meq/kg)
│   ├── 5. Seasoning supplier added to Approved Supplier List with enhanced monitoring
│   └── 6. Training: Incoming QC team on sensory evaluation for seasonings
├── Effectiveness Check: 6 months - zero seasoning-related complaints
├── Status: In Progress
└── DocStatus: Submitted
```

### 5. Management Review - Effectiveness Verification
```
Quality Review: QMR-2024-03
├── Type: Management Review
├── Period: Q1 2024
├── Status: Submitted
├── Agenda Items:
│   ├── Customer Complaint Trend: 3 in Q1 (vs 1 in Q4) - SEASONING ROOT CAUSE
│   ├── NC-2024-015 CAPA Status: CA completed, PA in progress
│   ├── Supplier Audit SA-2024-012: Findings → Supplier implementing temp monitoring
│   ├── Sensory Panel Implementation: 100% seasoning lots tested since 2024-04-01
│   └── KPI: Complaint Rate = 0.02% (target <0.05%)
├── Decisions:
│   ├── Approve continued enhanced monitoring for SeasoningCo
│   ├── Budget approved for IoT temp sensors at supplier warehouse
│   └── Next review: Q2 2024 - verify PA completion
├── DocStatus: Submitted
```

### 6. Verification - Subsequent Production Clean
```
Quality Inspection: QI-IN-2024-018 (Incoming - Seasoning lot SEAS-2024-009)
├── Inspection Type: Incoming
├── Reference: Purchase Receipt PR-2024-009
├── Readings:
│   ├── Peroxide Value: 3.2 meq/kg (Spec: ≤5) ✅
│   ├── Sensory Panel: PASS (No off-notes) ✅
│   ├── Moisture: 2.1% (Spec: ≤3%) ✅
│   └── Temperature on Receipt: 18°C (Spec: ≤25°C) ✅
├── Business Status: Accepted
└── DocStatus: Submitted

Quality Inspection: QI-OUT-2024-018 (Outgoing - Batch CHP-2024-018)
├── Inspection Type: Outgoing
├── Batch: CHP-2024-018 (made with SEAS-2024-009)
├── Sensory Panel: PASS ✅
├── Peroxide Value (finished): 2.8 meq/kg ✅
└── Business Status: Accepted
```

---

## Data Requirements

### Master Data
```yaml
# items.csv:
- Potato Chips 50g (FG)
- Seasoning Blend (RM) - batch tracking=1
- Frying Oil (RM)

# Customers (04_party_master.py):
- FreshMart Retail (Customer) - contact: Quality Manager

# Operations (08_operations.py):
- "Seasoning Application" operation with Incoming QC template

# QC Templates:
- Incoming: Seasoning - peroxide value, sensory, moisture, temp
- Outgoing: Finished product - sensory, peroxide, moisture, color
```

### Cache Keys
```python
# 04_party_master.py:
self.ctx.cache_set("customer_names", ["FreshMart Retail"])
self.ctx.cache_set("customer_contacts", {"FreshMart Retail": "Quality Manager"})

# 08_operations.py:
self.ctx.cache_set("qi_parameters_incoming", [
    ("Peroxide Value (meq/kg)", 0, 5),
    ("Sensory Evaluation", "Pass", "Fail"),
    ("Moisture (%)", 0, 3),
    ("Receipt Temperature (°C)", 0, 25),
])
self.ctx.cache_set("qi_parameters_outgoing", [
    ("Sensory Evaluation", "Pass", "Fail"),
    ("Peroxide Value (meq/kg)", 0, 5),
    ("Moisture (%)", 1.5, 2.5),
    ("Color (L*a*b*)", "60±5/10±3/30±5"),
])

# 11_employees.py:
self.ctx.cache_set("employee_names", ["Quality Manager", "Procurement Lead", "Incoming QC Technician", "Sensory Panelist"])

# 20_quality_procedure.py:
self.ctx.cache_set("quality_procedure_names", ["Incoming Seasoning Inspection", "Sensory Evaluation Procedure", "Customer Complaint Handling"])
```

---

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| 1 | Customer Feedback at priority 234 (shared) | `grep priority demostackkit/seeders/02_transactions/234_customer_feedback.py` |
| 2 | Complaint linked to batch & invoice | CFB batch = CHP-2024-015, invoice = SINV-2024-015 |
| 3 | NC raised from Customer Feedback | NC source = CFB-2024-015 |
| 4 | 5-Why root cause documented in NC | Root cause analysis field populated |
| 5 | CA includes recall, quarantine, rework | QA-CA-2024-015 actions list |
| 6 | PA addresses supplier system (temp monitoring) | QA-PA-2024-015 → IoT sensors, agreement update |
| 7 | Incoming QC updated with sensory panel | New QC param "Sensory Evaluation" on seasoning |
| 8 | Management Review verifies CAPA | QMR-2024-03 references NC-2024-015 |
| 9 | Subsequent batches pass enhanced QC | QI-IN-2024-018, QI-OUT-2024-018 all PASS |
| 10 | DocStatus equal distribution | All CFB, NC, CA, PA, QMR have mix |

---

## New/Updated Seeders

| Priority | File | Status |
|----------|------|--------|
| 234 | `demostackkit/seeders/02_transactions/234_customer_feedback.py` | **NEW - Shared** |
| 232 | `demostackkit/seeders/02_transactions/232_non_conformances.py` | **Shared** - Accept Customer Feedback as source |
| 233 | `demostackkit/seeders/02_transactions/233_quality_actions.py` | **Shared** - Link CA/PA to Customer Feedback |
| 235 | `demostackkit/seeders/02_transactions/235_quality_reviews.py` | **Shared** - Include complaint trend analysis |
| 230 | `demostackkit/seeders/02_transactions/230_outgoing_quality_inspections.py` | **Shared** - Enhanced sensory check |

---

## Unit Tests

```python
def test_scenario_4_customer_complaint():
    """Verify complaint → NC → 5-Why → CA/PA → review → verification flow."""
    # 1. Customer Feedback (priority 234) created as Complaint type
    # 2. NC created with source = Customer Feedback, 5-Why populated
    # 3. CA: recall, quarantine, rework, credit note - all linked to NC
    # 4. PA: sensory panel, supplier audit, agreement update, spec change
    # 5. Incoming QC template updated with sensory parameter
    # 6. Management Review references specific NC and CAPA status
    # 7. Subsequent incoming/outgoing QC pass with new parameters
    # 8. Seasoning lot traceability: complaint batch → supplier lot → new lots
```

---

## Demo Talking Points

1. **"Customer voice drives improvement"** - Complaint triggers systemic change
2. **"5-Why to root cause"** - Not symptom fixing, but supplier storage failure
3. **"Containment in hours"** - Recall across 15 locations in 2 days
4. **"Supplier partnership"** - Audit + agreement upgrade, not just blame
5. **"Sensory science"** - Human panel + chemical (peroxide) dual gate
6. **"Management Review closes loop"** - KPIs, decisions, budget for prevention
7. **"Verified prevention"** - 6 months zero complaints = PA effective

---

## Traceability Validation Steps

### Forward Traceability (RM → Customer)
```
1. Open Raw Material Batch: SEAS-2024-008 (Seasoning Blend)
   → Purchase Receipt: PR-2024-008 (Received 200kg)
   → Incoming QI: QI-IN-2024-008 (ACCEPTED - but peroxide not tested)
   → Work Orders: WO-2024-015, WO-2024-016, WO-2024-017 (Consumed 180kg)
   
2. Open FG Batches: CHP-2024-015, CHP-2024-016, CHP-2024-017 (Potato Chips 50g)
   → Job Cards: Each WO has JC-SEASONING with In-Process QI
   → Outgoing QI: QI-OUT-2024-015 (FAIL - off-flavor), QI-OUT-2024-016 (FAIL), QI-OUT-2024-017 (PASS)
   → Delivery Notes: DN-2024-015 (to FreshMart), DN-2024-016, DN-2024-017
   → Sales Invoices: SINV-2024-015, SINV-2024-016, SINV-2024-017
   → Customer: FreshMart Retail (15 locations)
   
3. Verify Batch Genealogy Report:
   → Reports → Stock → Batch Genealogy
   → Input: FG Batch CHP-2024-015
   → Output: Tree showing RM Batch SEAS-2024-008 → FG Batches CHP-2024-015/016/017
```

### Backward Traceability (Customer → RM)
```
1. Start from Customer Complaint: "Off-flavor in Potato Chips batch CHP-2024-015"
   → Customer Feedback: CFB-2024-015 (Complaint type)
   → Sales Invoice: SINV-2024-015
   → Delivery Note: DN-2024-015
   → Outgoing QI: QI-OUT-2024-015 (Sensory FAIL, peroxide elevated)
   → Work Order: WO-2024-015
   → Job Cards: In-Process QI on seasoning application (adhesion PASS, but sensory not checked in-process)
   → Raw Material Consumption: Seasoning batch SEAS-2024-008 (60kg)
   → Purchase Receipt: PR-2024-008
   → Incoming QI: QI-IN-2024-008 (Missing peroxide test!)
   → Supplier: SeasoningCo
   → Root Cause: Supplier storage at 30°C+ for 2 weeks → peroxide value exceeded
```

### Mass Balance Verification
```
Seasoning Received: 200kg (PR-2024-008)
Seasoning Consumed: 180kg (WO-015: 60kg + WO-016: 60kg + WO-017: 60kg)
Seasoning Remaining: 20kg (Stock Ledger - returned to supplier)
FG Produced: 
  - CHP-2024-015: 500kg (Recalled - 450kg returned, 50kg consumed)
  - CHP-2024-016: 500kg (Quarantined - 480kg returned, 20kg sampled)
  - CHP-2024-017: 500kg (500kg sold, CHP-2024-017-R reworked 100kg)
Total FG Output: 1500kg from 180kg seasoning (12.5% seasoning rate per BOM)
Yield: 1500kg / 180kg = 8.33 kg FG per kg seasoning (Expected: 8.0 per BOM = 8% seasoning)
✅ MASS BALANCE CLOSED (within rework variance)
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
✅ Versioning (for master data)
✅ Linked NC-CA-PA chain: CFB-2024-015 → NC-2024-015 → QA-CA-2024-015 → QA-PA-2024-015 → QMR-2024-03
```

### CAPA Traceability
```
NC-2024-015 (Customer Complaint)
├── Corrective Action: QA-CA-2024-015
│   ├── Recall CHP-2024-015: DN-2024-015-R (Credit Note CN-2024-015)
│   ├── Quarantine CHP-2024-016, CHP-2024-017
│   ├── Sensory eval: CHP-2024-016 FAIL, CHP-2024-017 PASS
│   ├── Supplier Return: PR-2024-008-R (SeasoningCo)
│   └── Rework: CHP-2024-017-R (New seasoning lot SEAS-2024-009)
├── Preventive Action: QA-PA-2024-015
│   ├── Sensory Panel at Incoming QC: Updated qi_parameters_incoming
│   ├── Supplier Audit: SA-2024-012 (SeasoningCo)
│   ├── Supplier Agreement: Temperature mapping + IoT monitoring
│   ├── Spec Change: Peroxide ≤5 meq/kg added to RM spec
│   └── Training: Incoming QC team on sensory evaluation
└── Effectiveness Verification: QMR-2024-03
    ├── 6 months zero seasoning complaints
    ├── QI-IN-2024-018 (SEAS-2024-009): Peroxide 3.2, Sensory PASS
    └── QI-OUT-2024-018 (CHP-2024-018): Sensory PASS, Peroxide 2.8
```

### Financial Traceability
```
Cost of Quality (CoQ) for NC-2024-015:
├── Internal Failure Costs:
│   ├── Rework CHP-2024-017-R: ₹15,000
│   ├── Quarantine handling: ₹5,000
│   └── Lab testing (sensory, peroxide): ₹8,000
├── External Failure Costs:
│   ├── Recall logistics (15 locations): ₹45,000
│   ├── Customer credit note CN-2024-015: ₹1,25,000
│   └── Brand reputation (estimated): ₹2,00,000
├── Appraisal Costs (Prevention):
│   ├── Supplier audit SA-2024-012: ₹35,000
│   ├── Sensory panel setup: ₹20,000
│   └── IoT temp sensors (supplier): ₹50,000
└── Total CoQ: ~₹5,03,000
→ Tracked via: Expense Claims linked to NC-2024-015, Supplier Return PR-2024-008-R, Credit Note CN-2024-015
```