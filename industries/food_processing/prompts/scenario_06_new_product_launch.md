# Scenario 6: New Product Launch Quality Gate

## Business Story
> "Launching Masala Potato Chips - new flavor, new process. Show stage-gate: Lab trials → Pilot → Scale-up → Commercial with full validation."

---

## Demo Objective
Demonstrate **new product introduction (NPI) quality gates** - laboratory development, pilot trials, process validation, commercial run with PPAP-style approval, and ongoing monitoring.

---

## Seeders Required (Execution Order)

| Priority | Seeder File | Type | Purpose |
|----------|-------------|------|---------|
| 100 | Item Master | Master | New FG: "Potato Chips - Masala 50g" with BOM |
| 110 | BOM | Master | BOM with new Masala Seasoning (RM) |
| 215 | Production (Lab Trial WOs) | Transaction | 3 Lab WOs (5kg each) - formula optimization |
| 215 | Production (Pilot WOs) | Transaction | 2 Pilot WOs (200kg each) - process validation |
| **217** | **In-Process QC (Shared)** | **Transaction** | **Pilot: In-Process QI on seasoning application, frying** |
| **230** | **Outgoing QC (Shared)** | **Transaction** | **Pilot: Outgoing QI - sensory, micro, chemical, shelf-life** |
| **232** | **Non Conformance (Shared)** | **Transaction** | **Pilot NC: "Seasoning adhesion variability - 15% out of spec"** |
| **233** | **Quality Action (Shared)** | **Transaction** | **CA: "Adjusted seasoning drum speed; added adhesion promoter"** |
| 215 | Production (Commercial WO) | Transaction | Commercial WO 2000kg - first saleable run |
| 235 | Quality Review (Shared) | Transaction | NPI Gate Review: Commercial Release Approval |

---

## Demo Script (Click Path)

### 1. New Product Master Data
```
Item: Potato Chips - Masala 50g (FG-MASALA-50G)
├── Item Group: Finished Goods - Snacks
├── Stock UOM: kg
├── Batch Tracking: Enabled
├── Shelf Life: 180 days
├── Quality Inspection: Required (Incoming/In-Process/Outgoing)
├── BOM: BOM-MASALA-50G v1.0
│   ├── Potatoes (RM) - 1.25 kg/kg FG
│   ├── Frying Oil (RM) - 0.35 kg/kg FG
│   ├── Masala Seasoning (RM) - 0.08 kg/kg FG ← NEW RM
│   └── Packaging Film (RM) - 0.02 kg/kg FG
└── Routing: Slicing → Blanching → Frying → Seasoning → Cooling → Packing
```

### 2. Laboratory Trials (3 iterations)
```
Work Order: WO-LAB-001 (5kg)
├── Purpose: Formula Development - Masala ratio optimization
├── Trial 1: Seasoning 6% → Flavor weak
├── Trial 2: Seasoning 8% → Good flavor, adhesion issues
├── Trial 3: Seasoning 8% + 0.2% Maltodextrin carrier → PASS
├── Sensory Panel: 8/10 panelists prefer Trial 3
├── Micro: APC <100, Yeast/Mold <10 ✅
└── Decision: Proceed to Pilot with Trial 3 formula

Work Order: WO-LAB-002 (5kg)
├── Purpose: Process parameter optimization (Fry temp/time)
├── Outcome: 180°C / 3.5 min optimal
└── Decision: Parameters locked for Pilot

Work Order: WO-LAB-003 (5kg)
├── Purpose: Shelf-life acceleration (35°C/75% RH)
├── 4-week data: Peroxide <5 meq/kg, Sensory PASS
└── Projected: 180 days at 25°C/60% RH
```

### 3. Pilot Runs (2 runs × 200kg)
```
Work Order: WO-PILOT-001 (200kg)
├── Batch: MCHP-2024-P01
├── Status: Completed
├── Job Cards:
│   ├── JC-SLICING ✅
│   ├── JC-BLANCHING ✅
│   ├── JC-FRYING ✅
│   ├── JC-SEASONING (In-Process QI)
│   │   ├── QI-IP-P01: Seasoning adhesion 85% (Spec: ≥90%) ❌
│   │   ├── QI-IP-P01: Seasoning distribution CV 18% (Spec: ≤10%) ❌
│   │   └── Action: Drum speed reduced 15%, maltodextrin increased to 0.3%
│   ├── JC-COOLING ✅
│   └── JC-PACKING ✅
├── Outgoing QI: QI-OUT-P01
│   ├── Sensory: PASS ✅
│   ├── Moisture: 2.1% ✅
│   ├── Oil: 33% ✅
│   ├── Salt: 1.6% ✅
│   ├── Micro: APC 200, Y&M <10 ✅
│   ├── Peroxide: 2.1 meq/kg ✅
│   └── Adhesion (retest): 92% ✅
└── Pilot 1: CONDITIONAL PASS (adhesion fix needed)

Work Order: WO-PILOT-002 (200kg)
├── Batch: MCHP-2024-P02 (with adhesion fix)
├── In-Process QI: QI-IP-P02 - Adhesion 94%, Distribution CV 8% ✅
├── Outgoing QI: QI-OUT-P02 - ALL PASS ✅
└── Pilot 2: FULL PASS → Proceed to Commercial
```

### 4. Pilot Non-Conformance & Correction
```
Non Conformance: NC-2024-P01
├── Subject: "Seasoning adhesion variability - Pilot batch MCHP-2024-P01"
├── Type: Process
├── Severity: Minor
├── Source: In-Process QI QI-IP-P01
├── Root Cause: Drum speed too high for new seasoning particle size; insufficient carrier
├── Corrective Action: QA-CA-P01
│   ├── Drum speed: 25 → 21 RPM
│   ├── Maltodextrin carrier: 0.2% → 0.3%
│   ├── Seasoning sieve: Added 300µm screen
│   └── Verification: Pilot 002 adhesion 94% ✅
└── DocStatus: Submitted
```

### 5. Commercial Run - First Saleable Batch
```
Work Order: WO-COMM-001 (2000kg)
├── Batch: MCHP-2024-001 (First Commercial)
├── Status: Completed
├── Job Cards: All ✅ (validated parameters)
├── In-Process QI: QI-IP-C01 (Every 500kg)
│   ├── Check 1 (500kg): Adhesion 93%, Dist CV 7% ✅
│   ├── Check 2 (1000kg): Adhesion 94%, Dist CV 6% ✅
│   ├── Check 3 (1500kg): Adhesion 92%, Dist CV 8% ✅
│   └── Check 4 (2000kg): Adhesion 93%, Dist CV 7% ✅
├── Outgoing QI: QI-OUT-C01
│   ├── Full panel: Sensory, Moisture, Oil, Salt, Color, Micro, Peroxide, Adhesion
│   └── ALL PASS ✅
└── Shelf-Life Study Initiated: Real-time (180 days) + Accelerated
```

### 6. NPI Gate Review - Commercial Release
```
Quality Review: QMR-NPI-MASALA-2024
├── Type: New Product Introduction Review
├── Product: Potato Chips - Masala 50g
├── Status: Submitted
├── Gate Criteria:
│   ├── ✅ Lab Trials: 3 iterations, formula locked
│   ├── ✅ Pilot Runs: 2 runs, 2nd run full pass
│   ├── ✅ Process Validation: CpK >1.33 on critical params
│   ├── ✅ Outgoing QC: Commercial batch all pass
│   ├── ✅ Shelf-Life: Protocol approved, accelerated started
│   ├── ✅ HACCP: Updated for masala seasoning (allergen: mustard)
│   ├── ✅ Allergen Control: Mustard segregated, validated cleaning
│   ├── ✅ Label Compliance: FSSAI approved, allergen declaration
│   ├── ✅ Supplier Approval: Masala Seasoning vendor qualified
│   └── ✅ Training: Operators trained on new parameters
├── Decision: APPROVED FOR COMMERCIAL PRODUCTION
├── Conditions:
│   ├── Real-time shelf-life data review at 30/60/90 days
│   ├── Monthly sensory panel for first 6 months
│   └── Annual HACCP re-validation
├── Sign-offs: QA Manager, Production Manager, R&D Lead, Plant Manager
└── DocStatus: Submitted
```

---

## Data Requirements

### Master Data
```yaml
# items.csv additions:
- Masala Seasoning (RM): batch_tracking=1, allergen=mustard
- Potato Chips - Masala 50g (FG): batch_tracking=1, shelf_life=180

# BOM:
- BOM-MASALA-50G v1.0 (from Lab Trial 3 formula)

# Operations (08_operations.py):
- "Seasoning Application" with In-Process QI template (adhesion, distribution)
- Allergen cleaning validation step
```

### Cache Keys
```python
# 08_operations.py:
self.ctx.cache_set("qi_parameters_in_process", [
    ("Seasoning Adhesion (%)", 90, 100),
    ("Seasoning Distribution CV (%)", 0, 10),
    ("Drum Speed (RPM)", 20, 25),
    ("Oil Temperature (°C)", 175, 185),
    ("Product Moisture (%)", 1.5, 2.5),
])

self.ctx.cache_set("qi_parameters_outgoing", [
    ("Sensory Evaluation", "Pass", "Fail"),
    ("Moisture (%)", 1.5, 2.5),
    ("Oil Content (%)", 30, 35),
    ("Salt (%)", 1.3, 1.7),
    ("Color (L*a*b*)", "60±5/10±3/30±5"),
    ("Peroxide Value (meq/kg)", 0, 5),
    ("APC (CFU/g)", 0, 10000),
    ("Yeast & Mold (CFU/g)", 0, 100),
    ("Seasoning Adhesion (%)", 90, 100),
])

# 11_employees.py:
self.ctx.cache_set("employee_names", ["R&D Technologist", "Sensory Panelist", "Pilot Plant Operator", "QA Manager", "Production Manager", "R&D Lead", "Plant Manager"])

# 20_quality_procedure.py:
self.ctx.cache_set("quality_procedure_names", ["NPI Gate Review Procedure", "Sensory Evaluation Procedure", "Seasoning Adhesion Test", "Allergen Cleaning Validation"])
```

---

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| 1 | New item with BOM created | FG-MASALA-50G + BOM-MASALA-50G |
| 2 | Lab trials (3 WOs) with formula evolution | WO-LAB-001/002/003 show progression |
| 3 | Pilot runs (2 WOs) with In-Process QI | WO-PILOT-001/002 + QI-IP-P01/P02 |
| 4 | In-Process QI at priority 217 (shared) | `grep priority 217_in_process` |
| 5 | Pilot NC on adhesion → CA fixes it | NC-2024-P01 + QA-CA-P01 |
| 6 | Commercial WO with validated params | WO-COMM-001 uses Pilot 002 params |
| 7 | NPI Gate Review at priority 235 (shared) | `grep priority 235_quality_reviews.py` |
| 8 | All gate criteria documented | QMR-NPI-MASALA-2024 checklist |
| 9 | Allergen (mustard) control in HACCP | HACCP updated, cleaning validated |
| 10 | DocStatus equal distribution | All docs have mix |

---

## New/Updated Seeders

| Priority | File | Status |
|----------|------|--------|
| 217 | `demostackkit/seeders/02_transactions/217_in_process_quality_inspections.py` | **Shared** - Adhesion, distribution params |
| 230 | `demostackkit/seeders/02_transactions/230_outgoing_quality_inspections.py` | **Shared** - Full NPI panel |
| 232 | `demostackkit/seeders/02_transactions/232_non_conformances.py` | **Shared** - Process NC from pilot |
| 233 | `demostackkit/seeders/02_transactions/233_quality_actions.py` | **Shared** - Process parameter CA |
| 235 | `demostackkit/seeders/02_transactions/235_quality_reviews.py` | **Shared** - NPI Gate Review type |

---

## Unit Tests

```python
def test_scenario_6_new_product_launch():
    """Verify NPI: Lab → Pilot → NC/CA → Commercial → Gate Review."""
    # 1. New FG + BOM created with masala seasoning
    # 2. 3 Lab WOs show formula evolution (6% → 8%+carrier)
    # 3. 2 Pilot WOs: 1st has adhesion NC, 2nd passes after CA
    # 4. In-Process QI (priority 217) catches adhesion issue
    # 5. NC → CA → Pilot 2 verification
    # 6. Commercial WO uses validated parameters
    # 7. NPI Gate Review (priority 235) has all criteria
    # 8. Allergen (mustard) in HACCP + cleaning validation
```

---

## Demo Talking Points

1. **"Stage-gate prevents recalls"** - Fail fast in lab/pilot, not market
2. **"In-Process QI = real-time control"** - Catch adhesion drift every 500kg
3. **"Pilot NC is a gift"** - Found issue before 2000kg commercial run
4. **"CpK >1.33 = capable process"** - Statistical validation, not hope
5. **"Allergen from day one"** - Mustard in masala → segregated line, validated clean
6. **"Gate Review = cross-functional sign-off"** - QA, Prod, R&D, Plant all approve
7. **"Shelf-life starts at launch"** - Real-time + accelerated, review at 30/60/90
8. **"Commercial batch = first revenue"** - Traceable to every pilot & lab trial

---

## Traceability Validation Steps

### Forward Traceability (RM → Commercial Product)
```
1. Open New Raw Material: Masala Seasoning (RM-MASALA)
   → Item Master: batch_tracking=1, allergen=mustard
   → Supplier: Qualified via Supplier Audit (SA-2024-012 equivalent)
   → Purchase Receipt: PR-MASALA-001 (Incoming QI: Peroxide, Sensory, Allergen swab PASS)
   
2. Lab Trials (3 iterations):
   → WO-LAB-001: Trial 1 (6% seasoning) → Flavor weak
   → WO-LAB-002: Trial 2 (8% seasoning) → Good flavor, adhesion issues
   → WO-LAB-003: Trial 3 (8% + 0.2% maltodextrin) → PASS
   → Each WO linked to sensory panel results, micro results
   
3. Pilot Runs (2 runs):
   → WO-PILOT-001 (MCHP-2024-P01): In-Process QI QI-IP-P01 (Adhesion 85% FAIL)
   → NC-2024-P01: Root cause → CA: Drum speed 25→21 RPM, maltodextrin 0.2%→0.3%
   → WO-PILOT-002 (MCHP-2024-P02): In-Process QI QI-IP-P02 (Adhesion 94% PASS)
   → Outgoing QI QI-OUT-P02: Full panel PASS
   
4. Commercial Run:
   → WO-COMM-001 (MCHP-2024-001): Uses Pilot 002 validated parameters
   → In-Process QI every 500kg (QI-IP-C01): All 4 checks PASS
   → Outgoing QI QI-OUT-C01: Full NPI panel PASS
   → Shelf-life study initiated (Real-time + Accelerated)
   
5. NPI Gate Review: QMR-NPI-MASALA-2024
   → All gate criteria documented with evidence
   → Decision: APPROVED FOR COMMERCIAL PRODUCTION
   → Sign-offs: QA Manager, Production Manager, R&D Lead, Plant Manager
```

### Backward Traceability (Customer Feedback → RM)
```
1. Start from Customer Feedback: "Masala chips from batch MCHP-2024-001 - flavor inconsistent"
   → Sales Invoice → Delivery Note → Batch MCHP-2024-001
   → Outgoing QI: QI-OUT-C01 (All PASS including Sensory 8.0/9)
   → In-Process QI: QI-IP-C01 (4 checks - all adhesion 92-94%, CV 6-8%)
   → Work Order: WO-COMM-001 (Validated params from Pilot 002)
   → Pilot 002: WO-PILOT-002 (MCHP-2024-P02) - Adhesion fix verified
   → Pilot 001: WO-PILOT-001 (MCHP-2024-P01) - Original adhesion NC found
   → NC-2024-P01: Root cause (drum speed, carrier %) → CA implemented
   → Lab Trial 3: WO-LAB-003 - Formula locked (8% + 0.3% maltodextrin)
   → Raw Material: Masala Seasoning lot from PR-MASALA-001
   → Incoming QI: Allergen swab (mustard) PASS, Peroxide PASS, Sensory PASS
   → Supplier: Qualified vendor with allergen control
```

### Mass Balance Verification
```
Masala Seasoning Consumption:
├── Lab Trials (3 × 5kg): ~1.2kg seasoning (8% of 15kg)
├── Pilot 001 (200kg): 16kg seasoning (8%)
├── Pilot 002 (200kg): 16kg seasoning (8%)
├── Commercial (2000kg): 160kg seasoning (8%)
└── Total: ~193.2kg seasoning

Potato Chips - Masala 50g Output:
├── Lab: 15kg (non-saleable)
├── Pilot 001: 200kg (non-saleable, rework/scrap)
├── Pilot 002: 200kg (non-saleable, or test market)
├── Commercial: 2000kg (Saleable - Batch MCHP-2024-001)
└── Total Saleable: 2000kg

Yield Verification:
├── BOM: 0.08 kg seasoning / kg FG
├── Commercial: 160kg seasoning → 2000kg FG = 0.08 ✅
├── Pilot 002: 16kg seasoning → 200kg FG = 0.08 ✅
└── Lab: 1.2kg seasoning → 15kg FG = 0.08 ✅

✅ MASS BALANCE CLOSED
```

### Audit Trail Verification
```
Every document has:
✅ Creation timestamp (automatic)
✅ Modified timestamp (automatic)
✅ Owner/User (who created)
✅ DocStatus (Draft/Submitted/Cancelled)
✅ Amendment history (BOM versions v1.0, v1.1 for formula changes)
✅ Print history (who printed when)
✅ Versioning (Item master, BOM, Routing)
✅ NPI Gate Review sign-offs recorded
✅ Allergen cleaning validation records attached
```

### CAPA Traceability
```
NC-2024-P01 (Pilot - Seasoning Adhesion Variability)
├── Root Cause: Drum speed too high for new seasoning particle size; insufficient carrier
├── Corrective Action: QA-CA-P01
│   ├── Drum speed: 25 → 21 RPM
│   ├── Maltodextrin carrier: 0.2% → 0.3%
│   ├── Seasoning sieve: Added 300µm screen
│   └── Verification: Pilot 002 adhesion 94% ✅
└── Preventive Action (Implicit in NPI Gate):
    ├── Process parameters locked after Pilot 002
    ├── In-Process QI frequency: Every 500kg on commercial
    ├── CpK >1.33 required on critical params
    ├── Allergen (mustard) control: Segregated line, validated cleaning
    └── Monthly sensory panel for first 6 months
```

### Financial Traceability
```
NPI Investment Tracking (linked to QMR-NPI-MASALA-2024):
├── R&D Costs:
│   ├── Lab trials (3 × 5kg): ₹75,000
│   ├── Sensory panels (3 trials × 10 panelists): ₹45,000
│   ├── Micro testing: ₹30,000
│   └── Accelerated shelf-life: ₹60,000
├── Pilot Costs:
│   ├── Pilot 001 (200kg): ₹2,00,000
│   ├── Pilot 002 (200kg): ₹2,00,000
│   ├── In-Process QI (adhesion tests): ₹25,000
│   └── Outgoing QI (full panel × 2): ₹80,000
├── Commercial Launch:
│   ├── Commercial run (2000kg): ₹15,00,000
│   ├── Packaging design/print: ₹3,00,000
│   ├── Marketing launch: ₹20,00,000
│   └── Real-time shelf-life (180 days): ₹1,50,000
├── Total NPI Investment: ~₹46,65,000
├── First Commercial Batch Revenue (2000kg @ ₹300/kg): ₹6,00,000
└── Break-even: ~8 commercial batches
→ Tracked via: Project accounting linked to NPI Gate Review, Expense Claims per WO
```