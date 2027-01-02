# Scenario 5: Cold Chain Excursion & HACCP Verification

## Business Story
> "Refrigerated truck temperature spikes during delivery. Show HACCP decision tree: evaluate, hold, test, release or reject."

---

## Demo Objective
Demonstrate **cold chain integrity management** - temperature excursion detection at receipt, HACCP-based risk assessment, product hold, accelerated testing, and evidence-based release/reject decision.

---

## Seeders Required (Execution Order)

| Priority | Seeder File | Type | Purpose |
|----------|-------------|------|---------|
| 210 | Purchase Order | Transaction | PO for Frozen Vegetables (IQF) from "Arctic Foods" |
| 212 | Purchase Receipt | Transaction | PR with temperature logger data showing excursion |
| **216** | **Incoming QC (Shared)** | **Transaction** | **Incoming QI: Truck temp logger shows -5°C spike to 8°C for 4 hrs** |
| **232** | **Non Conformance (Shared)** | **Transaction** | **NC: "Cold chain excursion - IQF vegetables truck PR-2024-022"** |
| **233** | **Quality Action - Corrective (Shared)** | **Transaction** | **CA: "HACCP evaluation; microbial challenge study; disposition"** |
| 214 | Purchase Invoice | Transaction | PI held pending QC disposition |
| 223 | Payment Entry | Transaction | Payment only after release |
| 230 | Outgoing QC (Shared) | Transaction | If released - final verification before use |

---

## Demo Script (Click Path)

### 1. Purchase Receipt with Temperature Excursion
```
Purchase Receipt: PR-2024-022
├── Supplier: Arctic Foods
├── PO: PO-2024-022 (Frozen Mixed Vegetables 500kg)
├── Items:
│   ├── IQF Green Peas - 200kg
│   ├── IQF Corn - 150kg
│   └── IQF Carrots - 150kg
├── Receipt Date: 2024-06-15
├── Temperature Logger: TRK-LOG-2024-022
│   ├── Set Point: -18°C
│   ├── Excursion: -5°C → 8°C (Duration: 4 hours 12 min)
│   ├── Time: 2024-06-15 02:00 - 06:12
│   └── Recovery: 8°C → -18°C (2 hours)
├── Driver Statement: "Reefer unit alarm at 02:15, reset at 06:30"
├── Warehouse Action: IMMEDIATE HOLD - moved to Quarantine Freezer
├── DocStatus: Submitted
└── Status: Received (On Hold - Quality)
```

### 2. Incoming QC - HACCP Evaluation
```
Quality Inspection: QI-IN-2024-022
├── Inspection Type: Incoming
├── Reference: Purchase Receipt PR-2024-022
├── Status: Submitted
├── Business Status: Rejected (On Hold - Pending HACCP)
├── HACCP Decision Tree:
│   ├── CCP-3B: Receiving Temperature Control
│   ├── Critical Limit: ≤ -10°C at receipt
│   ├── Measured: Product temp -2°C (surface), 1°C (core)
│   ├── Deviation: 8°C above critical limit for 4+ hours
│   ├── Risk Assessment:
│   │   ├── Pathogen Growth: Clostridium botulinum risk (anaerobic, temp abuse)
│   │   ├── Spoilage: Psychrotroph growth possible
│   │   └── Toxin Formation: If >4h at >5°C, botulinum toxin possible
│   ├── Decision: HOLD - Require microbiological challenge
│   └── Disposition Options:
│       ├── RELEASE: If challenge study negative + sensory OK
│       ├── REWORK: Blanch + refreeze (not for IQF)
│       └── REJECT: If positive or sensory fail
├── Readings:
│   ├── Product Surface Temp: -2°C (Spec: ≤-10°C) ❌
│   ├── Product Core Temp: 1°C (Spec: ≤-10°C) ❌
│   ├── Sensory (Thawed): Slight off-odor noted ⚠️
│   ├── Packaging Integrity: Intact ✅
│   └── Label/Traceability: Complete ✅
├── Inspector: Incoming QC Lead
└── DocStatus: Submitted
```

### 3. Non-Conformance - Cold Chain Excursion
```
Non Conformance: NC-2024-022
├── Subject: "Cold chain excursion - IQF vegetables truck PR-2024-022"
├── Type: Supplier / Cold Chain
├── Severity: Critical
├── Status: Open → Under Investigation → Root Cause → Disposition → Closed
├── Source: Incoming QI QI-IN-2024-022
├── Process Owner: Quality Manager / HACCP Team Leader
├── Details: "Truck TRK-LOG-2024-022 temperature excursion from -18°C to 8°C for 4h 12min. Product core temp 1°C at receipt. IQF vegetables (peas, corn, carrots) 500kg held in quarantine. HACCP evaluation required per CCP-3B deviation."
├── HACCP Team Evaluation:
│   ├── Hazard: C. botulinum growth & toxin formation (anaerobic, temp abuse)
│   ├── Likelihood: Moderate (4h at 8°C supports growth)
│   ├── Severity: High (botulism fatal)
│   ├── Risk Rating: HIGH
│   ├── Challenge Study Required: YES
│   └── Tests: APC, Coliforms, E. coli, C. botulinum screen, Sensory
├── Affected Quantity: 500kg (3 SKUs)
├── Financial Impact: ~₹2.5L inventory + testing
├── DocStatus: Submitted
```

### 4. Corrective Action - Challenge Study & Disposition
```
Quality Action: QA-CA-2024-022
├── Type: Corrective
├── Linked NC: NC-2024-022
├── Responsible: HACCP Team Leader / Micro Lab
├── Target Date: 2024-06-22 (7 days)
├── Actions:
│   ├── 1. Aseptic sampling: 10 subsamples per SKU (30 total)
│   ├── 2. Accelerated microbial challenge study (35°C/48h + 7°C/10d)
│   ├── 3. Sensory evaluation by trained panel (thawed & cooked)
│   ├── 4. Supplier RCA: Arctic Foods reefer maintenance logs
│   ├── 5. Carrier corrective: Carrier QA notified, unit serviced
│   └── 6. Disposition Decision Matrix:
│       ├── If ALL tests PASS + Sensory PASS → RELEASE to production
│       ├── If ANY pathogen POSITIVE → REJECT full lot
│       ├── If SPOILAGE elevated but pathogens NEG → REJECT (quality)
│       └── If INCONCLUSIVE → REJECT (precautionary)
├── Test Results (2024-06-20):
│   ├── APC: <100 CFU/g (Spec: <10^5) ✅
│   ├── Coliforms: <10 CFU/g (Spec: <10^2) ✅
│   ├── E. coli: <10 CFU/g (Spec: <10) ✅
│   ├── C. botulinum: NEGATIVE (PCR) ✅
│   └── Sensory: PASS (no off-flavors detected) ✅
├── Disposition: RELEASED - All criteria met
├── Verification: Outgoing QC on first production run PASSED
├── Status: Completed
└── DocStatus: Submitted
```

### 5. Supplier Root Cause & Preventive Action
```
Quality Action: QA-PA-2024-022
├── Type: Preventive
├── Linked NC: NC-2024-022
├── Responsible: Procurement / Supplier Quality
├── Target Date: 2024-08-15 (60 days)
├── Supplier RCA (Arctic Foods):
│   ├── Root Cause: Reefer unit compressor failure (bearing wear)
│   ├── Why: PM schedule 6-month, actual 9-month interval
│   ├── Why: Maintenance tracking spreadsheet not automated
│   └── Why: No carrier performance scorecard with PM compliance
├── Actions:
│   ├── 1. Carrier scorecard: PM compliance, temp excursion history, response time
│   ├── 2. Mandatory real-time temp tracking (IoT) for all frozen shipments
│   ├── 3. Arctic Foods: CMMS implementation for reefer PM (audit 2024-07)
│   ├── 4. Updated Supplier Agreement: Temp data upload required at delivery
│   ├── 5. Dual temperature loggers (supplier + carrier) for critical items
│   └── 6. Emergency protocol: Driver to call QC direct if alarm >30min
├── Effectiveness: Zero cold chain excursions in 12 months
├── Status: In Progress
└── DocStatus: Submitted
```

---

## Data Requirements

### Master Data
```yaml
# items.csv:
- IQF Green Peas (RM): batch_tracking=1, cold_chain=1
- IQF Corn (RM): batch_tracking=1, cold_chain=1
- IQF Carrots (RM): batch_tracking=1, cold_chain=1

# Suppliers (04_party_master.py):
- Arctic Foods: cold_chain_approved=1, reefer_required=1

# QC Parameters (08_operations.py):
- Incoming frozen: product_temp, surface_temp, sensory, packaging, micro_challenge
```

### Cache Keys
```python
# 04_party_master.py:
self.ctx.cache_set("supplier_names", ["Arctic Foods"])
self.ctx.cache_set("supplier_cold_chain", {"Arctic Foods": True})

# 08_operations.py:
self.ctx.cache_set("qi_parameters_incoming", [
    ("Product Core Temp (°C)", -18, -10),
    ("Product Surface Temp (°C)", -18, -10),
    ("Sensory Evaluation (Thawed)", "Pass", "Fail"),
    ("Packaging Integrity", "Pass", "Fail"),
    ("Micro Challenge Study", "Pass", "Fail"),
])

# 11_employees.py:
self.ctx.cache_set("employee_names", ["Incoming QC Lead", "Quality Manager", "HACCP Team Leader", "Micro Lab Analyst", "Procurement Lead"])

# 20_quality_procedure.py:
self.ctx.cache_set("quality_procedure_names", ["Frozen Receiving Procedure", "HACCP Deviation Protocol", "Micro Challenge Study Procedure", "Sensory Evaluation Procedure"])
```

---

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| 1 | PR with temperature logger data | PR-2024-022 has logger details in custom fields |
| 2 | Incoming QI at priority 216 (shared) | `grep priority demostackkit/seeders/02_transactions/216_incoming_quality_inspections.py` |
| 3 | HACCP decision tree documented | QI-IN-2024-022 has CCP, critical limit, risk assessment |
| 4 | NC severity = Critical for cold chain | NC-2024-022 severity = Critical |
| 5 | Micro challenge study in CA | QA-CA-2024-022 includes APC, Coliform, E. coli, C. botulinum |
| 6 | Disposition matrix with clear criteria | CA has PASS/FAIL decision rules |
| 7 | Supplier RCA goes to PM system failure | PA addresses CMMS, scorecard, IoT tracking |
| 8 | All tests negative → Release documented | Test results in CA resolution |
| 9 | DocStatus equal distribution | All docs have mix |

---

## New/Updated Seeders

| Priority | File | Status |
|----------|------|--------|
| 216 | `demostackkit/seeders/02_transactions/216_incoming_quality_inspections.py` | **NEW - Shared** |
| 232 | `demostackkit/seeders/02_transactions/232_non_conformances.py` | **Shared** - Cold chain specific logic |
| 233 | `demostackkit/seeders/02_transactions/233_quality_actions.py` | **Shared** - Challenge study, disposition matrix |
| 212 | `demostackkit/seeders/02_transactions/212_purchase_receipt.py` | **Update** - Temp logger fields |

---

## Unit Tests

```python
def test_scenario_5_cold_chain_excursion():
    """Verify PR temp logger → Incoming QI HACCP → NC → Challenge study → Disposition."""
    # 1. PR created with temperature excursion data (custom fields)
    # 2. Incoming QI (priority 216) evaluates per HACCP decision tree
    # 3. NC created with Critical severity, HACCP team evaluation
    # 4. CA includes specific micro tests + sensory + decision matrix
    # 5. Test results populated, disposition = RELEASE
    # 6. PA addresses carrier PM system, IoT tracking, scorecards
    # 7. Temperature logger data traceable from PR → QI → NC → CA
```

---

## Demo Talking Points

1. **"Temperature doesn't lie"** - IoT logger provides objective evidence
2. **"HACCP is a decision framework"** - Not guesswork: CCP → Critical Limit → Deviation → Risk → Action
3. **"Botulism is the fear"** - Anaerobic + temp abuse = C. botulinum risk (fatal)
4. **"Challenge study = scientific disposition"** - Not sensory alone, accelerated micro
5. **"Precautionary principle"** - Inconclusive = Reject (food safety first)
6. **"Carrier is part of your QA system"** - Scorecard, PM compliance, real-time data
7. **"Release with evidence"** - Every criterion documented, traceable

---

## Traceability Validation Steps

### Forward Traceability (RM → Production)
```
1. Open Raw Material Batches: IQF Green Peas, IQF Corn, IQF Carrots (from Arctic Foods)
   → Purchase Order: PO-2024-022 (500kg total)
   → Purchase Receipt: PR-2024-022 (Received with temp logger TRK-LOG-2024-022)
   → Temperature Logger Data: -18°C → 8°C for 4h 12min (Custom field on PR)
   → Warehouse Action: IMMEDIATE HOLD → Quarantine Freezer
   
2. Incoming QC: QI-IN-2024-022
   → HACCP Decision Tree: CCP-3B Receiving Temperature Control
   → Critical Limit: ≤-10°C at receipt
   → Measured: Core 1°C, Surface -2°C (DEVIATION)
   → Risk Assessment: C. botulinum growth possible
   → Business Status: Rejected (On Hold - Pending HACCP)
   
3. Non-Conformance: NC-2024-022 (Critical)
   → Source: Incoming QI QI-IN-2024-022
   → HACCP Team Evaluation documented
   → Affected Quantity: 500kg (3 SKUs)
   
4. Corrective Action: QA-CA-2024-022
   → Challenge Study: APC, Coliforms, E. coli, C. botulinum, Sensory
   → Test Results: ALL PASS
   → Disposition: RELEASED to production
   → Verification: Outgoing QC on first production run PASSED
   
5. Production Usage:
   → Work Orders using released IQF vegetables
   → In-Process QI on blanching/freezing
   → Outgoing QI on finished products
```

### Backward Traceability (Customer Complaint → RM)
```
1. Start from hypothetical: "Customer reports illness from product using IQF veg from PR-2024-022"
   → Sales Invoice → Delivery Note → Finished Goods Batch
   → Work Order → Job Cards → Raw Material Consumption
   → Purchase Receipt: PR-2024-022 (IQF Peas/Corn/Carrots)
   → Temperature Logger: TRK-LOG-2024-022 (Shows excursion)
   → Incoming QI: QI-IN-2024-022 (HACCP evaluation documented)
   → NC: NC-2024-022 (Challenge study results)
   → CA: QA-CA-2024-022 (All tests negative, released)
   → Supplier: Arctic Foods
   → Supplier RCA: Compressor bearing wear, PM interval 9mo vs 6mo
   → PA: QA-PA-2024-022 (Carrier scorecard, IoT tracking, CMMS)
```

### Mass Balance Verification
```
RM Received (PR-2024-022):
├── IQF Green Peas: 200kg
├── IQF Corn: 150kg
└── IQF Carrots: 150kg
Total: 500kg

RM Held in Quarantine: 500kg (Full lot)

Challenge Study Sampling:
├── 10 subsamples × 3 SKUs = 30 samples (aseptic)
└── Remaining after sampling: ~499.7kg

Disposition: RELEASED (All tests PASS)

Production Consumption (example):
├── WO-2024-030 (Vegetable Mix): 200kg Peas, 150kg Corn, 100kg Carrots
├── WO-2024-031 (Corn Only): 50kg Corn
└── Remaining Stock: 0kg Peas, 0kg Corn, 50kg Carrots

✅ MASS BALANCE CLOSED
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
✅ Temperature logger data embedded in PR custom fields
✅ HACCP decision tree documented in QI-IN-2024-022
✅ Challenge study lab reports attached to QA-CA-2024-022
```

### CAPA Traceability
```
NC-2024-022 (Cold Chain Excursion - Critical)
├── Corrective Action: QA-CA-2024-022
│   ├── Aseptic sampling: 30 subsamples
│   ├── Accelerated challenge study: 35°C/48h + 7°C/10d
│   ├── Sensory panel evaluation
│   ├── Supplier RCA: Arctic Foods reefer logs
│   ├── Carrier corrective: Unit serviced
│   └── Disposition Matrix: ALL PASS → RELEASED
├── Preventive Action: QA-PA-2024-022
│   ├── Carrier scorecard: PM compliance, temp history, response time
│   ├── Real-time IoT tracking for all frozen shipments
│   ├── Arctic Foods CMMS implementation (audit 2024-07)
│   ├── Supplier Agreement: Temp data upload at delivery
│   ├── Dual loggers (supplier + carrier) for critical items
│   └── Emergency protocol: Driver calls QC if alarm >30min
└── Effectiveness: Zero cold chain excursions in 12 months
```

### Financial Traceability
```
Cost of Quality (CoQ) for NC-2024-022:
├── Internal Failure Costs:
│   ├── Challenge study (30 samples × 5 tests): ₹75,000
│   ├── Sensory panel: ₹15,000
│   ├── Quarantine storage (7 days): ₹21,000
│   └── Delayed production: ₹50,000
├── External Failure Costs (Avoided):
│   ├── Potential recall: ₹5,00,000+
│   ├── Potential liability (botulism): ₹50,00,000+
│   └── Brand damage: ₹10,00,000+
├── Appraisal Costs (Prevention):
│   ├── IoT loggers (50 units): ₹2,50,000
│   ├── Carrier audit: ₹35,000
│   └── CMMS at supplier: ₹1,00,000
└── Total CoQ (Actual): ~₹1,61,000 vs Potential: ₹65,00,000+
→ Tracked via: Lab test invoices linked to QA-CA-2024-022, Quarantine storage charges, IoT procurement PO
```