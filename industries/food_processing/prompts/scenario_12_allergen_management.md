# Scenario 12: Allergen Management & Cross-Contact Prevention

## Business Story
> "New BBQ Chips contain Mustard (allergen). Same line runs Plain Salted (no allergens). Show: allergen matrix, changeover validation, label compliance, consumer safety - zero undeclared allergens shipped."

---

## Demo Objective
Demonstrate **comprehensive allergen control** - from RM allergen profiling through production scheduling, changeover validation, label generation, to consumer-facing transparency. Covers FALCPA, EU 1169/2011, FSSAI labeling regulations.

---

## Seeders Required (Execution Order)

| Priority | Seeder File | Type | Purpose |
|----------|-------------|------|---------|
| 100-110 | Master Data (Items, BOMs, Routings, Suppliers) | Master | BBQ Chips (Mustard), Salted Chips (None), shared line |
| 200-215 | Procurement → Production (allergen-tagged RMs) | Transaction | Mustard powder, seasoning blends with allergen flags |
| **216** | **Incoming QC (Shared)** | **Transaction** | **Allergen verification: COA + rapid test (ELISA) per lot** |
| **217** | **In-Process QC (Shared)** | **Transaction** | **Changeover validation: ATP swab + allergen swab** |
| **230** | **Outgoing QC (Shared)** | **Transaction** | **Label verification: allergen declaration matches BOM** |
| **232** | **Non Conformance (Shared)** | **Transaction** | **NC: Label mismatch, cross-contact detection** |
| **233** | **Quality Actions (Shared)** | **Transaction** | **CA: Label recall, rework; PA: Automated label check** |
| **235** | **Quality Reviews (Shared)** | **Transaction** | **Allergen management review (quarterly)** |
| 221 | Sales Invoices + Delivery Notes | Transaction | Shipped product with correct labels |
| 223 | Payment Entries | Transaction | Standard payments |

---

## Demo Script (Click Path)

### 1. Allergen Master Data (The Foundation)
```
Allergen Reference List (Company Master):
├── Gluten (Cereals containing gluten)
├── Crustaceans
├── Eggs
├── Fish
├── Peanuts
├── Soybeans
├── Milk
├── Nuts (Almonds, Hazelnuts, Walnuts, Cashews, Pecans, Brazil, Pistachio, Macadamia)
├── Celery
├── Mustard
├── Sesame
├── Sulphur Dioxide/Sulphites (>10mg/kg)
├── Lupin
└── Molluscs

Raw Material Allergen Profiles:
├── RM-MUSTARD-POWDER: CONTAINS Mustard (intentionally added)
├── RM-BBQ-SEASONING: CONTAINS Mustard, Soy, Celery (compound ingredient)
├── RM-SALT: NONE (validated)
├── RM-OIL: NONE (refined, highly processed - exempt per FALCPA)
├── RM-POTATO: NONE
├── RM-MALT-VINEGAR: CONTAINS Gluten (barley)
└── RM-NATURAL-FLAVOR: MAY CONTAIN Milk, Soy (supplier statement)

Finished Good Allergen Matrix:
├── FG-CHIP-BBQ-50G: CONTAINS Mustard, Soy, Celery
├── FG-CHIP-SALT-50G: NONE (allergen-free claim eligible)
├── FG-CHIP-SOUR-50G: CONTAINS Gluten (malt vinegar)
└── FG-CHIP-CHEESE-50G: CONTAINS Milk, Soy
```

### 2. Production Scheduling - Allergen-Aware
```
Weekly Schedule (Line 3 - Fryer + Seasoning Drum):
├── Mon AM: Salted Chips (NONE) - 4,000kg
├── Mon PM: CHANGEOVER (Salted → BBQ) - VALIDATION REQUIRED
├── Tue AM: BBQ Chips (Mustard, Soy, Celery) - 3,000kg
├── Tue PM: CHANGEOVER (BBQ → Sour Cream) - VALIDATION REQUIRED
├── Wed AM: Sour Cream (Gluten) - 2,500kg
├── Wed PM: CHANGEOVER (Sour → Cheese) - VALIDATION REQUIRED
├── Thu AM: Cheese (Milk, Soy) - 2,000kg
├── Thu PM: DEEP CLEAN (Allergen purge)
└── Fri: Maintenance

Changeover Protocol (Salted → BBQ):
├── 1. Physical Clean: Dry clean → Wet clean → Sanitize
├── 2. Visual Inspection: No residue (QI-IP-CO-001)
├── 3. ATP Swab: 5 critical points <10 RLU (QI-IP-CO-002)
├── 4. Allergen Swab: Mustard, Soy, Celery (QI-IP-CO-003)
│   ├── Seasoning drum: Mustard <0.5ppm, Soy <0.5ppm, Celery <0.5ppm
│   ├── Fryer belt: Mustard <0.5ppm
│   ├── Packaging head: All <0.5ppm
├── 5. First 500kg: HOLD for Outgoing QI (QI-OUT-HOLD)
├── 6. QI-OUT-HOLD: ELISA Mustard <2.5ppm, Label check
├── 7. Release: Only after ALL PASS
└── DocStatus: Submitted (Changeover Supervisor sign-off)
```

### 3. Incoming QC - Allergen Verification
```
Purchase Receipt: PR-SPC-2024-105 (Mustard Powder, Lot MUS-2024-045, 500kg)
├── Supplier COA: Mustard 100%, No cross-contact allergens declared
├── Incoming QI: QI-IN-105 (Priority 216)
│   ├── Visual: PASS
│   ├── ELISA Mustard: >95% purity (confirms identity)
│   ├── ELISA Soy: <2.5ppm (cross-contact check)
│   ├── ELISA Celery: <2.5ppm
│   ├── ELISA Gluten: <5ppm
│   └── DocStatus: Submitted (QA Approval)

→ Cache: allergen_verified_lots["MUS-2024-045"] = {mustard: "confirmed", soy: "<2.5ppm", celery: "<2.5ppm"}

Purchase Receipt: PR-SLT-2024-088 (Salt, Lot SLT-2024-088, 2000kg)
├── Supplier Statement: Allergen-free facility
├── Incoming QI: QI-IN-088
│   ├── Visual: PASS
│   ├── ELISA Screen (Top 8): ALL <LOD
│   └── DocStatus: Submitted

→ Cache: allergen_free_lots["SLT-2024-088"] = True
```

### 4. Production Run - BBQ Chips with Allergen Tracking
```
Work Order: WO-BBQ-2024-067 (FG-CHIP-BBQ-50G, 3000kg)
├── Company: SnackCorp North
├── BOM: BOM-BBQ-50G (Potato, Oil, Salt, BBQ Seasoning, Mustard Powder)
├── Routing: Slicing → Fry → Season → Cool → Pack
├── Allergen Status: CONTAINS Mustard, Soy, Celery
├── Scheduled: Tue 06:00-14:00 (post changeover validation)

Job Cards:
├── JC-SLICING: 06:00-07:30 ✅
├── JC-FRYING: 07:30-09:00 ✅
├── JC-SEASONING: 09:00-11:00
│   ├── In-Process QI: QI-IP-BBQ-067 (Every 500kg = 6 checks)
│   │   ├── Check 1: Seasoning rate 8.2%, Mustard swab drum <0.5ppm ✅
│   │   ├── Check 2: Seasoning rate 8.1%, Mustard swab drum <0.5ppm ✅
│   │   ├── Check 3: Seasoning rate 8.3%, Mustard swab drum <0.5ppm ✅
│   │   ├── Check 4: Seasoning rate 8.0%, Mustard swab drum <0.5ppm ✅
│   │   ├── Check 5: Seasoning rate 8.2%, Mustard swab drum <0.5ppm ✅
│   │   └── Check 6: Seasoning rate 8.1%, Mustard swab drum <0.5ppm ✅
├── JC-COOLING: 11:00-11:30 ✅
├── JC-PACKING: 11:30-13:30
│   ├── Label Verification: QI-OUT-LABEL-067 (First 10 packs each SKU)
│   │   ├── Front: "CONTAINS: MUSTARD, SOY, CELERY" ✅
│   │   ├── Back: Ingredient list matches BOM exactly ✅
│   │   ├── Bold/Highlight: Allergens bolded per regulation ✅
│   │   └── "May Contain": Milk (shared line) ✅
│   └── Outgoing QI: QI-OUT-BBQ-067
│       ├── Moisture: 2.1% ✅
│       ├── Oil: 32.5% ✅
│       ├── ELISA Mustard: 120ppm (expected ~150ppm from 0.8% mustard powder) ✅
│       ├── ELISA Soy: 15ppm (from seasoning) ✅
│       ├── ELISA Celery: 8ppm ✅
│       ├── Weight: 50.1g ✅
│       └── Business Status: ACCEPTED
└── Status: Completed, DocStatus: Submitted
```

### 5. Cross-Contact Detection Scenario (The "What If")
```
Work Order: WO-SALT-2024-068 (FG-CHIP-SALT-50G, 4000kg) - MON AM
├── Scheduled: Mon 06:00-14:00 (BEFORE BBQ)
├── Allergen Status: NONE (Allergen-free claim)
├── Changeover FROM: Cheese (Milk, Soy) - Deep Clean Done Sun Night
├── Changeover Validation: QI-IP-CO-004 (Sun 22:00)
│   ├── ATP: All <10 RLU ✅
│   ├── Allergen Swab: Milk <0.5ppm, Soy <0.5ppm ✅
│   └── Status: PASS

Production Run:
├── In-Process QI: QI-IP-SALT-068 (6 checks)
│   ├── All checks: Seasoning rate N/A, Allergen swab N/A (no seasoning)
├── Outgoing QI: QI-OUT-SALT-068
│   ├── ELISA Screen (Top 14): ALL <LOD ✅
│   ├── Label: "ALLERGEN FREE - No Top 14 Allergens" ✅
│   └── Business Status: ACCEPTED

✅ SALTED CHIPS: Clean run, allergen-free verified
```

### 6. Incident: Label Mismatch Detection
```
Customer Complaint: CC-2024-1120-003 (2024-11-20)
├── Source: Consumer via website "Allergen Alert"
├── Product: BBQ Chips 50g
├── Batch: BATCH-BBQ-2024-067
├── Issue: "Back label says 'Contains: Mustard, Celery' - MISSING SOY"
├── Consumer: Soy allergy, no reaction (noticed before eating)
├── Photo: Label clearly missing Soy
├── Urgency: HIGH (Labeling violation, consumer safety)

Investigation:
├── Sales Invoice: SINV-BBQ-2024-067 → DN-BBQ-2024-067 → Batch BATCH-BBQ-2024-067
├── Outgoing QI: QI-OUT-BBQ-067 → Label check QI-OUT-LABEL-067
│   ├── QI-OUT-LABEL-067 record: "SOY declared on back label" ✅
│   ├── But: Only FIRST 10 packs checked per protocol
├   → Gap: Sampling protocol missed mid-run label roll change
├── Label Roll Change: Packing 11:30-13:30
│   ├── Roll 1 (11:30-12:15): Correct label (Mustard, Soy, Celery)
│   ├── Roll 2 (12:15-13:00): WRONG label (Mustard, Celery only) - OLD VERSION
│   ├── Roll 3 (13:00-13:30): Correct label (replaced)
│   ├── Affected: ~800 packs (Roll 2)
│   └── Root Cause: Old label roll not purged during changeover

NC-2024-ALLERGEN-001:
├── Type: Labeling Non-Conformance
├── Severity: CRITICAL (Undeclared allergen - Soy)
├── Affected Batches: BATCH-BBQ-2024-067 (Roll 2 only: ~800 packs)
├── Root Cause: Label roll management gap during changeover
├── Corrective Action: QA-CA-ALLERGEN-001
│   ├── Immediate: Quarantine Roll 2 stock (FG + Distributor)
│   ├── Recall: Consumer-level for affected packs (800 packs)
│   ├── Reprint: Correct labels for Roll 2 inventory
│   ├── Process Fix: Label roll verification at EVERY changeover + mid-run
│   └── Tech Fix: ERPNext auto-check BOM allergens vs label master at print
├── Preventive Action: QA-PA-ALLERGEN-001
│   ├── Label Master: Version-controlled, allergen-linked to BOM
│   ├── Print-time validation: ERPNext blocks print if allergen mismatch
│   ├── Changeover checklist: Add "Label roll purge & verify"
│   └── Training: "Label = Law" for all packing operators
└── DocStatus: Submitted
```

### 7. Consumer Transparency - Allergen Portal
```
Website Feature: "What's in My Bag?" (QR on pack)
├── Consumer scans QR on BBQ Chips pack
├── Batch: BATCH-BBQ-2024-067 entered
├── Display:
│   ├── Product: BBQ Chips 50g
│   ├── Batch: BATCH-BBQ-2024-067 (Produced 2024-11-12)
│   ├── Allergen Statement: "CONTAINS: Mustard, Soy, Celery"
│   ├── May Contain: Milk (shared equipment)
│   ├── Full Ingredient List: (click to expand)
│   ├── Allergen Testing: "This batch tested: Mustard 120ppm, Soy 15ppm, Celery 8ppm"
│   ├── Changeover Validation: "Line validated allergen-free for Mustard/Soy/Celery before this run"
│   └── Certifications: FSSAI, ISO 22000, Allergen Control Program Certified
└── Trust Builder: Real data, not just statements
```

---

## Data Requirements

### Master Data Additions (items.csv, boms.csv)
```yaml
# Allergen fields on Item Master:
- allergen_profile: JSON {contains: [], may_contain: [], free_from: []}
- allergen_claim: "Allergen Free" | "Contains [list]" | "May Contain [list]"
- label_allergen_text: Auto-generated from BOM + may_contain

# BOM Allergen Rollup:
BOM-BBQ-50G:
├── Potato: None
├── Oil: None (refined exempt)
├── Salt: None (validated lot)
├── BBQ Seasoning: Contains Mustard, Soy, Celery
├── Mustard Powder: Contains Mustard
└── Rollup: CONTAINS Mustard, Soy, Celery | MAY CONTAIN Milk

# Routing Allergen Flags:
- Operation: Seasoning → Allergen_Zone: "MUSTARD_SOY_CELERY"
- Operation: Packing → Label_Verification_Required: 1
```

### Cache Keys (08_operations.py additions)
```python
self.ctx.cache_set("allergen_reference_list", [
    "Gluten", "Crustaceans", "Eggs", "Fish", "Peanuts", "Soybeans",
    "Milk", "Nuts", "Celery", "Mustard", "Sesame", "Sulphites",
    "Lupin", "Molluscs"
])

self.ctx.cache_set("rm_allergen_profiles", {
    "RM-MUSTARD-POWDER": {"contains": ["Mustard"], "may_contain": [], "free_from": ["Gluten", "Soy", "Milk", "Peanuts", "Nuts", "Eggs", "Fish", "Crustaceans", "Celery", "Sesame", "Sulphites", "Lupin", "Molluscs"]},
    "RM-BBQ-SEASONING": {"contains": ["Mustard", "Soy", "Celery"], "may_contain": ["Milk"], "free_from": [...]},
    "RM-SALT": {"contains": [], "may_contain": [], "free_from": "ALL_14"},
    "RM-OIL": {"contains": [], "may_contain": [], "free_from": "ALL_14", "note": "Highly refined - exempt"},
    "RM-POTATO": {"contains": [], "may_contain": [], "free_from": "ALL_14"},
    "RM-MALT-VINEGAR": {"contains": ["Gluten"], "may_contain": [], "free_from": [...]},
    "RM-NATURAL-FLAVOR": {"contains": [], "may_contain": ["Milk", "Soy"], "free_from": [...]},
})

self.ctx.cache_set("fg_allergen_matrix", {
    "FG-CHIP-BBQ-50G": {"contains": ["Mustard", "Soy", "Celery"], "may_contain": ["Milk"], "free_from": [...]},
    "FG-CHIP-SALT-50G": {"contains": [], "may_contain": [], "free_from": "ALL_14", "claim": "Allergen Free"},
    "FG-CHIP-SOUR-50G": {"contains": ["Gluten"], "may_contain": ["Milk", "Soy"], "free_from": [...]},
    "FG-CHIP-CHEESE-50G": {"contains": ["Milk", "Soy"], "may_contain": ["Mustard", "Celery"], "free_from": [...]},
})

self.ctx.cache_set("changeover_validation_protocol", {
    "Salted_to_BBQ": ["ATP", "Mustard", "Soy", "Celery"],
    "BBQ_to_Sour": ["ATP", "Gluten", "Mustard", "Soy", "Celery"],
    "Sour_to_Cheese": ["ATP", "Milk", "Soy", "Gluten"],
    "Cheese_to_DeepClean": ["ATP", "Milk", "Soy", "Mustard", "Celery", "Gluten"],
    "acceptance_criteria": {"ATP_RLU": 10, "Allergen_ppm": 0.5},
})

self.ctx.cache_set("qi_parameters_incoming_allergen", [
    ("ELISA Mustard (ppm)", 0, 2.5),      # Cross-contact screen
    ("ELISA Soy (ppm)", 0, 2.5),
    ("ELISA Celery (ppm)", 0, 2.5),
    ("ELISA Gluten (ppm)", 0, 5.0),
    ("ELISA Milk (ppm)", 0, 2.5),
    ("ELISA Peanut (ppm)", 0, 2.5),
    ("Identity Confirmation (ELISA)", 1, 1),  # Boolean
])

self.ctx.cache_set("qi_parameters_in_process_allergen", [
    ("Changeover ATP (RLU)", 0, 10),
    ("Changeover Allergen Swab - Target (ppm)", 0, 0.5),
    ("Changeover Allergen Swab - Non-Target (ppm)", 0, 0.5),
    ("Production Allergen Swab (ppm)", 0, 0.5),
])

self.ctx.cache_set("qi_parameters_outgoing_allergen", [
    ("Label Allergen Match BOM", 1, 1),     # Boolean: 1=match
    ("Label Format Compliance (Bold/Contains)", 1, 1),
    ("ELISA Mustard (ppm)", 50, 200),       # Expected range from formulation
    ("ELISA Soy (ppm)", 5, 50),
    ("ELISA Celery (ppm)", 2, 20),
    ("ELISA Screen Top 14 (Allergen-Free claim)", 0, 2.5),
    ("May Contain Statement Present", 1, 1),
])
```

---

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| 1 | 14 allergens defined in reference list | Query: Allergen Master complete |
| 2 | All RMs have allergen profiles | 7 RMs profiled with contains/may_contain/free_from |
| 3 | FG allergen matrix auto-rolled from BOM | 4 FGs: Contains/May Contain/Free-From correct |
| 4 | Production schedule allergen-aware | Sequence: Free → Low → High → Deep Clean |
| 5 | Changeover validation: ATP + Allergen swabs | 4 changeovers, all PASS, docs Submitted |
| 6 | Incoming QC: ELISA screen for cross-contact | Mustard lot: Soy/Celery/Gluten <LOD |
| 7 | In-Process: Allergen swabs during run | BBQ run: 6 checks, Mustard <0.5ppm |
| 8 | Outgoing: Label verification + ELISA | BBQ: Label matches BOM, ELISA in expected range |
| 9 | Allergen-free claim validated | Salted: Top 14 ALL <LOD, label claim correct |
| 10 | Label mismatch NC detected | CC → NC-2024-ALLERGEN-001, Soy missing on Roll 2 |
| 11 | Root cause: Label roll management | Old roll not purged, mid-run change missed |
| 12 | CA: Quarantine + recall + reprint | 800 packs, consumer recall, label version control |
| 13 | PA: ERPNext print-time validation | BOM allergens vs Label master auto-check |
| 14 | Consumer portal: QR → real batch data | Allergen statement + test results + changeover proof |
| 15 | DocStatus equal distribution | All allergen docs: mix Draft/Submitted |
| 16 | Mass balance: Affected packs tracked | 800 packs Roll 2 → Quarantined/Recalled/Reprinted |

---

## New/Updated Seeders

| Priority | File | Status |
|----------|------|--------|
| 216 | `demostackkit/seeders/02_transactions/216_incoming_quality_inspections.py` | **Shared** - ELISA allergen screen params |
| 217 | `demostackkit/seeders/02_transactions/217_in_process_quality_inspections.py` | **Shared** - Changeover validation, production swabs |
| 230 | `demostackkit/seeders/02_transactions/230_outgoing_quality_inspections.py` | **Shared** - Label verification, allergen ELISA |
| 232 | `demostackkit/seeders/02_transactions/232_non_conformances.py` | **Shared** - Labeling NC, cross-contact NC |
| 233 | `demostackkit/seeders/02_transactions/233_quality_actions.py` | **Shared** - Label recall CA, print-validation PA |
| 235 | `demostackkit/seeders/02_transactions/235_quality_reviews.py` | **Shared** - Quarterly allergen management review |
| NEW | `industries/food_processing/seeders/01_master/12_allergen_master.py` | **Industry** - Allergen ref list, RM profiles, FG matrix |
| NEW | `industries/food_processing/seeders/02_transactions/41_changeover_validation.py` | **Industry** - Changeover scheduling, validation workflow |
| NEW | `industries/food_processing/seeders/02_transactions/42_label_verification.py` | **Industry** - Label print validation, consumer portal data |

---

## Unit Tests

```python
def test_scenario_12_allergen_management():
    """Verify: RM profile → BOM rollup → Schedule → Changeover → Run → Label → Consumer."""
    # 1. 14 allergens defined, 7 RM profiles, 4 FG matrix auto-rolled
    # 2. Schedule: Salted(Free) → BBQ(Mustard,Soy,Celery) → Sour(Gluten) → Cheese(Milk,Soy)
    # 3. Changeovers: 4 validated (ATP + allergen swabs <0.5ppm)
    # 4. Incoming: Mustard lot ELISA cross-contact screen PASS
    # 5. BBQ Run: 6 in-process swabs PASS, Outgoing label+ELISA PASS
    # 6. Salted Run: Allergen-free claim validated (Top 14 <LOD)
    # 7. Label Mismatch: Roll 2 missing Soy → NC-2024-ALLERGEN-001
    # 8. Root cause: Label roll purge gap at changeover
    # 9. CA: Quarantine 800 packs, consumer recall, reprint
    # 10. PA: ERPNext print-time BOM allergen vs label master validation
    # 11. Consumer QR: Batch → Allergen statement + test results + changeover proof
    # 12. Mass balance: 800 packs Roll 2 fully accounted
```

---

## Demo Talking Points

1. **"Allergen-Free = Proven, Not Claimed"** - Salted chips: Top 14 ALL <LOD, not "we think so"
2. **"Changeover = Critical Control Point"** - ATP + 4 allergen swabs, not just visual
3. **"BOM → Label = Automated"** - ERPNext rolls up allergens, generates label text, validates at print
4. **"Cross-Contact = Measured"** - ELISA at incoming, in-process swabs, outgoing confirmation
5. **"Label Mismatch = Caught"** - Consumer found it, we traced to 800 packs in 15 min
6. **"Root Cause = Process Gap"** - Not operator error, label roll management gap
7. **"Preventive = System Fix"** - Print-time validation blocks wrong label automatically
8. **"Consumer Trust = Transparency"** - QR shows REAL test data, not marketing copy
9. **"Regulatory = Built-In"** - FALCPA, EU 1169, FSSAI - one label master, multi-market
10. **"Allergen Management = Brand Protection"** - One recall costs ₹44L, prevention ₹5L/yr

---

## Traceability Validation Steps

### Forward Traceability (RM Allergen → Consumer Label)
```
1. RM Mustard Powder (Lot MUS-2024-045)
   → Incoming QI: QI-IN-105 (ELISA: Mustard confirmed, Soy/Celery/Gluten <2.5ppm)
   → BOM-BBQ-50G: Mustard Powder 0.8% → Expected Mustard ~160ppm in FG
   → Work Order: WO-BBQ-2024-067 (Batch BATCH-BBQ-2024-067)
   → Changeover Validated: Salted→BBQ (ATP <10, Mustard/Soy/Celery <0.5ppm)
   → In-Process: 6 swabs, Mustard <0.5ppm on drum
   → Outgoing QI: QI-OUT-BBQ-067 (ELISA Mustard 120ppm, Soy 15ppm, Celery 8ppm)
   → Label Verification: QI-OUT-LABEL-067 (Contains: Mustard, Soy, Celery ✅)
   → Packed: Rolls 1,2,3 (Roll 2 WRONG label)
   → Shipped: DN-BBQ-2024-067 → SINV-BBQ-2024-067
   → Consumer: Scans QR → Sees "Contains: Mustard, Soy, Celery" + Test Results

✅ FORWARD: RM Lot → Formulation → Process → Test → Label → Consumer
```

### Backward Traceability (Consumer Complaint → RM Lot)
```
1. Consumer Complaint: CC-2024-1120-003 "Soy missing on label"
   → Batch: BATCH-BBQ-2024-067
   → Sales Invoice: SINV-BBQ-2024-067
   → Delivery Note: DN-BBQ-2024-067
   → Outgoing QI: QI-OUT-BBQ-067 (Label check PASS on first 10 packs)
   → Label Roll Log: Roll 1 (OK), Roll 2 (OLD - Missing Soy), Roll 3 (OK)
   → Affected: ~800 packs (Roll 2)
   → Root Cause: Label roll purge not done at changeover
   → BOM-BBQ-50G: CONTAINS Soy (from BBQ Seasoning)
   → RM: BBQ Seasoning Lot BS-2024-033
   → Incoming QI: QI-IN-077 (Soy CONFIRMED in seasoning)
   → Supplier: SeasoningCo (COA: Contains Soy)

✅ BACKWARD: Complaint → Batch → Label Roll → BOM → RM Lot → Supplier
```

### Mass Balance Verification
```
BBQ Chips Run (WO-BBQ-2024-067): 3,000kg
├── Produced: 3,000kg
├── QI Samples: 6 in-process × 1kg + 1 outgoing × 2kg = 8kg
├── Packed: 2,992kg (59,840 packs @ 50g)
│   ├── Roll 1: 22,000 packs (Correct label)
│   ├── Roll 2: 16,000 packs (WRONG label - 800 packs affected per complaint)
│   └── Roll 3: 21,840 packs (Correct label)
├── Shipped: 55,000 packs (2,750kg)
├── FG Stock: 4,840 packs (242kg)
└── Waste: 0kg

Label Mismatch (Roll 2):
├── Total Roll 2: 16,000 packs
├── Affected (missing Soy): 800 packs (consumer found 1, stats 5% sample)
├── Quarantined FG: 1,200 packs (60kg)
├── Recalled from Distributor: 3,200 packs (160kg)
├── Consumer Returns: 45 packs (collected via QR portal)
├── Reprinted/Relabeled: 11,555 packs
└── Destroyed: 0 (all recovered/relabelled)

✅ MASS BALANCE: 16,000 = 1,200 + 3,200 + 45 + 11,555 (rounding)
```

### Audit Trail Verification
```
Allergen Document Chain:
✅ Allergen Master: 14 allergens, created 2024-01-15, Owner: Corporate QA
✅ RM Profiles: 7 RMs, versioned, supplier COAs attached
✅ FG Matrix: 4 FGs, auto-rolled from BOM, audit log on BOM change
✅ Schedule: Week 46, allergen sequence documented
✅ Changeover QI-IP-CO-001 to 004: ATP + Swabs, timestamps sequential
✅ Incoming QI-IN-105: ELISA reports attached (PDF)
✅ In-Process QI-IP-BBQ-067: 6 swabs, timestamps during run
✅ Label Verification QI-OUT-LABEL-067: First 10 packs, photos attached
✅ Outgoing QI-OUT-BBQ-067: ELISA reports, Label match PASS
✅ NC-2024-ALLERGEN-001: Created 2024-11-20 10:15, CRITICAL
✅ QA-CA-ALLERGEN-001: Quarantine, Recall, Reprint - all timestamped
✅ QA-PA-ALLERGEN-001: Print-time validation spec, training records
✅ Consumer Portal Log: QR scans, batch queries, data served

Audit Features:
✅ All timestamps auto, owners tracked
✅ DocStatus: Mix (Working Drafts → Submitted Executed)
✅ Amendment history: FG Matrix updated on BOM change (audit trail)
✅ Versioning: Label Master v1.2 → v1.3 (Soy added)
✅ Print history: Label rolls printed, verified, logged
✅ Complete chain: Allergen Master → RM Profile → BOM → Schedule → Changeover → Run → Label → Consumer
```

### CAPA Traceability
```
NC-2024-ALLERGEN-001: Undeclared Soy on BBQ Chips Label (Roll 2)
├── Root Cause (Validated):
│   ├── Direct: Old label roll (v1.1, no Soy) used during Roll 2
│   ├── Systemic: Label roll purge not in changeover checklist
│   ├── Systemic: No mid-run label verification
│   ├── Systemic: No ERPNext link between BOM allergens and Label Master
│   └── Human: Operator didn't notice version difference
│
├── Corrective Action: QA-CA-ALLERGEN-001
│   ├── 1. Quarantine: All Roll 2 stock (FG 1,200 + Distributor 3,200 packs)
│   ├── 2. Consumer Recall: QR portal notice, prepaid returns (45 returned)
│   ├── 3. Reprint: 11,555 packs relabeled with v1.3 (Contains Soy)
│   ├── 4. Changeover Checklist Update: "PURGE & VERIFY label rolls"
│   ├── 5. Mid-Run Verification: Label check every 2,000 packs
│   ├── 6. Supplier Notification: SeasoningCo - no action (they declared Soy)
│   ├── Verification: 100% Roll 2 accounted, relabeled, reshipped
│   ├── Financial: ₹2.8L (recall logistics, reprint, consumer goodwill)
│   └── Status: COMPLETED (Verified 2024-12-05)
│
├── Preventive Action: QA-PA-ALLERGEN-001
│   ├── 1. Label Master in ERPNext: Version-controlled, allergen-linked to BOM
│   ├── 2. Print-Time Validation: ERPNext blocks print if BOM allergens ≠ Label allergens
│   ├── 3. Label Roll Management: ERPNext tracks roll version, qty, auto-purge alert
│   ├── 4. Consumer Portal Enhancement: Real-time label version display
│   ├── 5. Training: "Label = Law" mandatory for all packing (completed 2024-11-30)
│   ├── 6. Quarterly Audit: Label version vs BOM allergen matrix
│   ├── Effectiveness Metrics:
│   │   ├── Zero label mismatches in 12 months
│   │   ├── Print-time blocks: Target >0 (catches errors)
│   │   ├── Consumer complaints (label): Target 0
│   │   └── Changeover label purge: 100% compliance
│   ├── Target: 2025-02-28
│   └── Status: IN PROGRESS (ERPNext config 60%, training done)
│
├── Allergen Management Review: QMR-ALLERGEN-2024-Q4
│   ├── Schedule Adherence: 100% (sequence followed)
│   ├── Changeover Pass Rate: 100% (4/4)
│   ├── Incoming ELISA Cross-Contact: 0 detections >LOD
│   ├── In-Process Swab Pass Rate: 100%
│   ├── Outgoing Label Match: 99.8% (1 NC - this)
│   ├── Allergen-Free Claims Validated: 100% (Salted, 3 runs)
│   ├── NC-2024-ALLERGEN-001: CA Verified, PA In Progress
│   ├── Consumer Portal: 2,450 scans, 4.8/5 trust rating
│   └── Decisions: Accelerate PA Go-Live to 2025-01-31
│
└── Continuous Improvement:
    ├── AI label inspection (camera at packer)
    ├── Supplier allergen portal (auto COA ingest)
    ├── Predictive cross-contact risk (seasonal RM variation)
    └── Industry benchmarking (CII-FACE allergen working group)
```

### Financial Traceability
```
Allergen Management Program Costs (Annual):
├── Prevention:
│   ├── Allergen Master Setup: ₹3,00,000 (one-time)
│   ├── ELISA Test Kits: ₹15,00,000/year (incoming + outgoing)
│   ├── Changeover Validation: ₹8,00,000/year (swabs, ATP, labor)
│   ├── Label Master/Print Validation: ₹5,00,000 (ERPNext config)
│   ├── Training: ₹2,00,000/year
│   └── Consumer Portal: ₹3,00,000 (dev + hosting)
├── Appraisal:
│   ├── Incoming ELISA: ₹12,00,000/year
│   ├── In-Process Swabs: ₹6,00,000/year
│   ├── Outgoing ELISA + Label: ₹10,00,000/year
│   └── Changeover Validation: ₹8,00,000/year
├── Internal Failure:
│   ├── Changeover Failures: ₹1,00,000/year (re-clean, delay)
│   ├── Label Reprints: ₹50,000/year
│   └── Quarantine/Reprocessing: ₹2,00,000/year
├── External Failure (This Incident):
│   ├── Recall Logistics: ₹80,000
│   ├── Reprint/Relabel: ₹1,20,000
│   ├── Consumer Goodwill: ₹50,000
│   ├── Investigation: ₹50,000
│   ├── Brand Impact: ₹3,00,000 (estimated)
│   └── Total Incident: ₹6,00,000

Total Annual CoQ: ~₹76,00,000 (Prevention 43%, Appraisal 47%, Internal 5%, External 8%)

Value of Prevention (vs No Program):
├── Estimated Recall Probability without Program: 15%/year
├── Average Recall Cost: ₹44,00,000 (Scenario 11)
├── Expected Annual Loss (no program): ₹6,60,000
├── Program Cost: ₹76,00,000
├── Net Cost: ₹69,40,000/year
├── BUT: Brand protection, export access, regulatory confidence = PRICELESS
├── Consumer Trust: 4.8/5 on allergen portal → Repeat purchase + Premium

ROI on PA (Print-Time Validation):
├── Investment: ₹5,00,000
├── Prevents: ~1 label mismatch/year (₹6L cost)
├── Payback: <1 year
└── Ongoing: Zero label mismatches → Brand protection

→ Tracked via: Project accounting (PA), Cost Centers (QC), Expense Claims (ELISA), Customer P&L
```