# Scenario 2: Supplier Quality Failure & Return to Vendor

## Business Story
> "A supplier delivers contaminated raw material. Show the rejection, non-conformance, CAPA, and return process."

---

## Demo Objective
Demonstrate **supplier quality failure handling** - from incoming QC rejection through Return to Vendor, Non-Conformance, Corrective & Preventive Actions, and supplier management.

---

## Seeders Required (Execution Order)

| Priority | Seeder File | Type | Purpose |
|----------|-------------|------|---------|
| 211 | Purchase Receipt | Transaction | GRN for 2000kg Tomato Paste, batch **TOM-2024-005** |
| **216** | **Incoming QC (Shared)** | **Transaction** | **QI: Microbial 5000 CFU/g (limit 1000), Foreign Material YES → REJECTED** |
| 213 | Purchase Receipt Return | Transaction | Return Qty: 2000kg, Reason: "Quality Failure - Microbial" |
| 212 | Purchase Invoice | Transaction | PI created but **on hold** due to rejection |
| **232** | **Non Conformance (Shared)** | **Transaction** | **NC: "Tomato Paste Microbial 5000 CFU/g - Supplier ABC Farms"** |
| **233** | **Quality Action - Corrective (Shared)** | **Transaction** | **CA: "Supplier CAPA requested; incoming inspection enhanced to 100% microbial"** |
| **233** | **Quality Action - Preventive (Shared)** | **Transaction** | **PA: "Added microbial testing at supplier loading point"** |
| 234 | Quality Meeting (Shared) | Transaction | "Supplier Quality Review - ABC Farms" with NC linked in minutes |

---

## Demo Script (Click Path)

### 1. Rejected Incoming Inspection
```
Purchase Receipt: PR-2024-005 (Tomato Paste, 2000kg, batch TOM-2024-005)
└── Quality Inspection: QI-IN-2024-005
    ├── Inspection Type: Incoming
    ├── Status: Submitted (DocStatus=1)
    ├── Business Status: Rejected
    ├── Readings:
    │   ├── Microbial Count: 5000 CFU/g (Spec: ≤1000) ❌
    │   ├── Foreign Material: YES (Spec: NO) ❌
    │   ├── pH: 4.2 (Spec: 3.8-4.1) ⚠️
    │   └── Brix: 28.5 (Spec: 28-30) ✅
    └── Inspector: Quality Assurance Manager
```

### 2. Return to Vendor
```
Purchase Receipt Return: PRR-2024-005
├── References: PR-2024-005
├── Return Qty: 2000kg (100%)
├── Reason: Quality Failure - Microbial contamination
├── Warehouse: Quality Hold
├── Status: Submitted
└── Linked Quality Inspection: QI-IN-2024-005
```

### 3. Non-Conformance (Root Cause)
```
Non Conformance: NC-2024-005
├── Subject: "Tomato Paste Microbial 5000 CFU/g - Supplier ABC Farms"
├── Type: Supplier
├── Severity: Critical
├── Status: Open → Under Investigation → Resolved
├── Source: Quality Inspection QI-IN-2024-005
├── Process Owner: Quality Assurance Manager
├── Details: "Deviation detected during routine Incoming Inspection. Immediate containment: affected batch quarantined in Quality Hold warehouse. Root cause analysis initiated per CAPA procedure."
├── Corrective Action: "Rejected incoming lot; supplier CAPA requested; alternate lot released."
├── Preventive Action: "Enhanced supplier audit program with focus on cold chain compliance."
└── DocStatus: Submitted
```

### 4. Quality Actions (CAPA)
```
Corrective Action: QA-CA-2024-005
├── Type: Corrective
├── Linked Non Conformance: NC-2024-005
├── Responsible: Quality Assurance Manager
├── Completion By: +7 days
├── Resolution: "Rejected incoming lot; supplier CAPA requested; alternate lot released."
└── DocStatus: Submitted

Preventive Action: QA-PA-2024-005
├── Type: Preventive
├── Linked Non Conformance: NC-2024-005
├── Responsible: Procurement Manager
├── Completion By: +30 days
├── Resolution: "Enhanced supplier audit program with focus on cold chain compliance."
└── DocStatus: Submitted
```

### 5. Supplier Quality Review Meeting
```
Quality Meeting: QM-2024-005
├── Type: Supplier Quality Review
├── Title: "Supplier Quality Review - ABC Farms"
├── Status: Closed (Submitted)
├── Date: 2024-01-15
├── Agenda:
│   ├── Review of previous meeting action items
│   ├── ABC Farms performance: 3 NCs in 6 months
│   ├── Non-conformance and corrective action status (NC-2024-005)
│   ├── Supplier CAPA effectiveness
│   └── Decision: Probationary status, 100% inspection for 3 months
└── Minutes:
    ├── Linked: NC-2024-005 - "Supplier CAPA received, under review"
    ├── Linked: QA-CA-2024-005 - "Corrective action verified"
    └── Linked: QA-PA-2024-005 - "Audit program updated"
```

### 6. Purchase Invoice Status
```
Purchase Invoice: PI-2024-005
├── Supplier: ABC Farms
├── Status: Draft (on hold)
├── Blocked: Yes - "Quality rejection QI-IN-2024-005"
├── Amount: ₹0 (not posted)
└── Action: Wait for replacement lot or credit note
```

---

## Data Requirements

### Master Data
```yaml
# items.csv:
- Tomato Paste (RM): batch_tracking=1, quality_inspection_template=Incoming QC Template

# suppliers.csv:
- ABC Farms (Tomato Paste supplier) - flagged for quality issues
- Backup Supplier (alternate)

# Quality Inspection Parameters (incoming):
("Microbial Count (CFU/g)", 0, 1000),
("Foreign Material (0/1)", 0, 0),
("pH", 3.8, 4.1),
("Brix (°Bx)", 28, 30)
```

### Cache Keys (set by master seeders)
```python
# 08_operations.py or 03_items.py:
self.ctx.cache_set("qi_parameters_incoming", [
    ("Temperature (°C)", 0, 5),
    ("Brix (°Bx)", 8, 15),
    ("pH", 3.0, 4.0),
    ("Microbial Count (CFU/g)", 0, 1000),
    ("Foreign Material (0/1)", 0, 0),
])

# 20_quality_procedure.py:
self.ctx.cache_set("quality_procedure_names", ["Incoming Inspection Procedure"])

# 11_employees.py:
self.ctx.cache_set("employee_names", ["Quality Assurance Manager", "Procurement Manager"])
```

---

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| 1 | Incoming QI REJECTED with out-of-spec readings | QI shows Microbial 5000 (>1000), Foreign Material YES |
| 2 | Non Conformance auto-linked from rejected QI | NC source references QI-IN-2024-005 |
| 3 | Corrective Action references NC | QA-CA-2024-005 → non_conformance = NC-2024-005 |
| 4 | Preventive Action addresses root cause | QA-PA-2024-005 → "Enhanced supplier audit program" |
| 5 | Return to Vendor created | PRR-2024-005 exists, qty 2000kg |
| 6 | Purchase Invoice blocked/on-hold | PI-2024-005 status = Draft, not submitted |
| 7 | Quality Meeting documents supplier review | QM-2024-005 minutes link NC + Actions |
| 8 | DocStatus equal distribution | NC, CA, PA all have Draft/Submitted/Cancelled mix |

---

## New/Updated Seeders

| Priority | File | Status |
|----------|------|--------|
| 216 | `demostackkit/seeders/02_transactions/216_incoming_quality_inspections.py` | **NEW - Shared** |
| 232 | `demostackkit/seeders/02_transactions/232_non_conformances.py` | **NEW - Shared** (migrate from food_processing) |
| 233 | `demostackkit/seeders/02_transactions/233_quality_actions.py` | **NEW - Shared** (migrate from food_processing) |
| 234 | `demostackkit/seeders/02_transactions/234_quality_meetings.py` | **NEW - Shared** (migrate from food_processing) |
| 213 | `demostackkit/seeders/02_transactions/213_purchase_receipt_return.py` | **Existing Shared** - ensure links to rejected QI |

---

## Unit Tests

```python
def test_scenario_2_supplier_quality_failure():
    """Verify supplier rejection → RTV → NC → CAPA flow."""
    # 1. Incoming QI (priority 216) REJECTED with microbial > limit
    # 2. Purchase Receipt Return created referencing QI
    # 3. Non Conformance created with source = Quality Inspection
    # 4. Corrective Action linked to NC (mandatory)
    # 5. Preventive Action linked to NC (systemic fix)
    # 6. Purchase Invoice in Draft (blocked)
    # 7. Quality Meeting minutes reference NC + Actions
    # 8. All DocStatus: Draft/Submitted/Cancelled distribution
```

---

## Traceability Validation Steps

### Forward Traceability (Reception → Disposition)
```
1. Open Purchase Receipt: PR-2024-005 (Tomato Paste, batch TOM-2024-005)
   → Shows: Qty 2000kg, Warehouse: Quality Hold, Status: Received
   
2. Open Incoming QI: QI-IN-2024-005
   → Linked to: PR-2024-005
   → Readings: Microbial 5000 CFU/g (FAIL), Foreign Material YES (FAIL)
   → Business Status: Rejected
   
3. Open Purchase Receipt Return: PRR-2024-005
   → References: PR-2024-005
   → Qty: 2000kg (100% returned)
   → Linked QI: QI-IN-2024-005
   → Warehouse: Quality Hold → Supplier Returns
   
4. Verify Stock Ledger for batch TOM-2024-005:
   → PR-2024-005: +2000kg (Quality Hold)
   → PRR-2024-005: -2000kg (Quality Hold)
   → Net: 0kg (Fully returned)
   → No consumption in production
```

### Backward Traceability (NC → Source)
```
1. Start from Non Conformance: NC-2024-005
   → Subject: "Tomato Paste Microbial 5000 CFU/g - Supplier ABC Farms"
   → Source: Quality Inspection QI-IN-2024-005
   → Click QI-IN-2024-005
   
2. Quality Inspection QI-IN-2024-005
   → Reference: Purchase Receipt PR-2024-005
   → Click PR-2024-005
   
3. Purchase Receipt PR-2024-005
   → Supplier: ABC Farms
   → Batch: TOM-2024-005
   → Qty: 2000kg
   → Click Supplier: ABC Farms
   
4. Supplier: ABC Farms
   → Supplier Scorecard: Shows 3 NCs in 6 months
   → Previous NCs: NC-2024-001, NC-2024-003
   → Supplier CAPA History: Linked to QA-CA-2024-005
```

### CAPA Traceability
```
NC-2024-005 (Root Cause)
    ├── QA-CA-2024-005 (Corrective)
    │     ├── Action: Rejected lot, Supplier CAPA requested
    │     ├── Verification: PRR-2024-005 created, alternate lot released
    │     └── Status: Completed
    │
    ├── QA-PA-2024-005 (Preventive)
    │     ├── Action: Enhanced supplier audit program
    │     ├── KPI: Audit frequency increased for high-risk suppliers
    │     └── Status: In Progress
    │
    └── QM-2024-005 (Quality Meeting)
          ├── Minutes link: NC-2024-005, QA-CA-2024-005, QA-PA-2024-005
          ├── Decision: Probationary status, 100% inspection 3 months
          └── Follow-up: Next meeting review CAPA effectiveness
```

### Financial Traceability
```
Purchase Invoice: PI-2024-005
   → Supplier: ABC Farms
   → Status: Draft (Blocked)
   → Amount: ₹0 (Not posted to GL)
   → Blocking Reason: "Quality rejection QI-IN-2024-005"
   → Resolution Path:
        Option A: Credit Note from supplier → PI cancelled
        Option B: Replacement lot received → New QI → PI submitted
        Option C: Dispute → Legal → Write-off
```

---

## Demo Talking Points

1. **"Zero-touch rejection"** - Incoming QC automatically triggers hold
2. **"Complete CAPA loop"** - NC → Root Cause → Corrective → Preventive → Verify
3. **"Supplier accountability"** - CAPA tracked to supplier, audit program enhanced
4. **"Financial control"** - Invoice blocked until quality resolved
5. **"Audit trail"** - Every decision documented, meeting minutes as evidence
6. **"Risk-based"** - Critical severity → immediate containment + 100% inspection
7. **"100% return traceability"** - PR → QI → PRR → Stock Ledger net zero
8. **"Supplier performance linkage"** - NC → Scorecard → Audit → Probation