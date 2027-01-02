# Scenario 9: Shelf-Life Study & Expiry Management

## Business Story
> "Real-time & accelerated shelf-life data drives expiry dates. Show study design, pull points, trend analysis, and FIFO/FEFO warehouse execution."

---

## Demo Objective
Demonstrate **shelf-life management** - protocol design, accelerated & real-time studies, statistical trend analysis, expiry date setting, warehouse FEFO execution, and expiry alerts.

---

## Seeders Required (Execution Order)

| Priority | Seeder File | Type | Purpose |
|----------|-------------|------|---------|
| 100 | Item Master | Master | FG with shelf_life_days, accelerated/real-time protocols |
| 215 | Production (Study Batches) | Transaction | WOs for study batches (3 lots, accelerated + real-time) |
| **230** | **Outgoing QC (Shared)** | **Transaction** | **Pull Point QIs: T0, T30, T60, T90, T120, T180 (accel); T0, T30, T60, T90, T180 (real)** |
| **235** | **Quality Review (Shared)** | **Transaction** | **Shelf-Life Report: Statistical analysis, expiry recommendation** |
| 215 | Production (Commercial) | Transaction | Commercial WOs with assigned expiry dates |
| 220 | Delivery Note | Transaction | DN with batch expiry dates |
| 230 | Outgoing QC (Shared) | Transaction | Pre-shipment QI: expiry verification |
| **235** | **Quality Review (Shared)** | **Transaction** | **Expiry Alert Review: Monthly near-expiry report** |

---

## Demo Script (Click Path)

### 1. Shelf-Life Protocol & Study Design
```
Item: Potato Chips - Masala 50g (FG-MASALA-50G)
├── Shelf Life: 180 days (Provisional)
├── Study Protocol: SL-PROTOCOL-MASALA-2024
├── Study Design:
│   ├── Accelerated: 35°C / 75% RH (Q10=2 → 1 week = 1 month)
│   ├── Real-Time: 25°C / 60% RH
│   ├── Batches: 3 production lots (MCHP-2024-S01, S02, S03)
│   ├── Pull Points (Accelerated): 0, 1, 2, 3, 4, 6 weeks
│   ├── Pull Points (Real-Time): 0, 1, 2, 3, 6 months
│   ├── Test Parameters:
│   │   ├── Sensory (Flavor, Texture, Appearance) - Hedonic 9-pt
│   │   ├── Peroxide Value (meq/kg) - Oxidation
│   │   ├── Free Fatty Acids (%) - Hydrolysis
│   │   ├── Moisture (%) - Texture/Stability
│   │   ├── Water Activity (aw) - Micro stability
│   │   ├── Micro: APC, Y&M, Coliforms, Salmonella
│   │   ├── Color (L*a*b*) - Visual quality
│   │   └── Package Integrity - Seal, headspace O2
│   └── Acceptance Criteria: Defined per parameter
├── Statistical Method: Arrhenius modeling, sensory regression
├── Status: Approved
└── DocStatus: Submitted
```

### 2. Study Batches Production
```
Work Order: WO-SL-001 (MCHP-2024-S01 - 500kg)
├── Purpose: Shelf-Life Study Batch 1
├── Production Date: 2024-01-15
├── Job Cards: Standard validated process ✅
├── Initial QI (T0): QI-OUT-SL-001-T0
│   ├── Sensory: 8.2/9 ✅
│   ├── Peroxide: 1.8 meq/kg ✅
│   ├── FFA: 0.15% ✅
│   ├── Moisture: 2.0% ✅
│   ├── aw: 0.35 ✅
│   ├── Micro: APC<100, Y&M<10 ✅
│   └── Color: L*=62, a*=8, b*=32 ✅

Work Order: WO-SL-002 (MCHP-2024-S02 - 500kg)
├── Production Date: 2024-01-22 (1 week offset)
└── Initial QI: QI-OUT-SL-002-T0 - Similar to S01 ✅

Work Order: WO-SL-003 (MCHP-2024-S03 - 500kg)
├── Production Date: 2024-01-29 (2 week offset)
└── Initial QI: QI-OUT-SL-003-T0 - Similar ✅
```

### 3. Pull Point Testing (Accelerated - 35°C/75% RH)
```
Quality Inspection: QI-OUT-SL-001-T1W (Week 1 ≈ 1 month)
├── Batch: MCHP-2024-S01
├── Time Point: 1 Week Accelerated
├── Results:
│   ├── Sensory: 7.8/9 (Δ -0.4)
│   ├── Peroxide: 3.2 meq/kg (Δ +1.4)
│   ├── FFA: 0.22% (Δ +0.07)
│   ├── Moisture: 2.1% (Δ +0.1)
│   ├── aw: 0.36 (Δ +0.01)
│   ├── Micro: APC 500, Y&M <10 ✅
│   └── Color: L*=61, a*=8, b*=31

Quality Inspection: QI-OUT-SL-001-T4W (Week 4 ≈ 4 months)
├── Time Point: 4 Weeks Accelerated
├── Results:
│   ├── Sensory: 6.5/9 (Δ -1.7) ⚠️ Approaching limit (6.0)
│   ├── Peroxide: 6.8 meq/kg (Δ +5.0) ❌ EXCEEDS LIMIT (5.0)
│   ├── FFA: 0.45% (Δ +0.30)
│   ├── Moisture: 2.4% (Δ +0.4)
│   ├── aw: 0.39 (Δ +0.04)
│   ├── Micro: APC 5000, Y&M 50 ⚠️
│   └── Color: L*=58, a*=7, b*=29

Quality Inspection: QI-OUT-SL-001-T6W (Week 6 ≈ 6 months)
├── Time Point: 6 Weeks Accelerated
├── Results:
│   ├── Sensory: 5.2/9 (Δ -3.0) ❌ FAIL (limit 6.0)
│   ├── Peroxide: 12.5 meq/kg ❌
│   ├── FFA: 0.78% ❌
│   └── Overall: PRODUCT FAILED at ~5 months accelerated
```

### 4. Real-Time Study (25°C/60% RH) - Ongoing
```
Quality Inspection: QI-OUT-SL-001-T3M (Month 3)
├── Batch: MCHP-2024-S01 (Real-Time)
├── Results:
│   ├── Sensory: 7.5/9 ✅
│   ├── Peroxide: 3.5 meq/kg ✅
│   ├── FFA: 0.25% ✅
│   └── All PASS at 3 months

Quality Inspection: QI-OUT-SL-001-T6M (Month 6)
├── Batch: MCHP-2024-S01 (Real-Time)
├── Results:
│   ├── Sensory: 6.8/9 ✅
│   ├── Peroxide: 4.2 meq/kg ✅
│   ├── FFA: 0.32% ✅
│   └── All PASS at 6 months (Study ongoing to 9 months)
```

### 5. Shelf-Life Report & Expiry Setting
```
Quality Review: QMR-SL-MASALA-2024
├── Type: Shelf-Life Study Report
├── Product: Potato Chips - Masala 50g
├── Protocol: SL-PROTOCOL-MASALA-2024
├── Batches Tested: MCHP-2024-S01, S02, S03
├── Study Status: Accelerated Complete, Real-Time at 6/9 months
├── Accelerated Modeling (Arrhenius):
│   ├── Peroxide kinetics: k = 0.023 week⁻¹ at 35°C
│   ├── Ea = 85 kJ/mol (literature for lipid oxidation)
│   ├── Predicted at 25°C: 180 days to 5 meq/kg limit
│   ├── Sensory kinetics: Linear decline, 6.0 at ~170 days
│   └── Conservative model: 165 days
├── Real-Time Data (6 months):
│   ├── All parameters within spec at 180 days
│   ├── Trend extrapolation supports 180 days
│   └── No micro growth at 6 months (aw 0.35)
├── Statistical Analysis:
│   ├── Peroxide: 95% CI at 180 days = 4.8 ± 0.6 meq/kg
│   ├── Sensory: 95% CI at 180 days = 6.5 ± 0.4
│   └   Both below limits with 95% confidence
├── Recommendation: **180 DAYS SHELF LIFE CONFIRMED**
├── Conditions:
│   ├── Continue real-time to 9 months (confirmatory)
│   ├── Monitor peroxide quarterly on production
│   ├── Sensory panel monthly for first year
│   └── Re-validate if process/raw material change
├── Approved By: QA Manager, R&D Lead, Plant Manager
├── Effective: 2024-08-01
└── DocStatus: Submitted
```

### 6. Commercial Production with Expiry Dates
```
Work Order: WO-COMM-005 (MCHP-2024-005 - 2000kg)
├── Production Date: 2024-08-15
├── Expiry Date: 2025-02-11 (180 days)
├── Batch: MCHP-2024-005
├── Outgoing QI: QI-OUT-C05 - ALL PASS ✅
└── Status: Completed

Delivery Note: DN-2024-055
├── Customer: FreshMart Retail
├── Batch: MCHP-2024-005
├── Expiry Date: 2025-02-11 (Printed on label)
├── Days Remaining at Ship: 175 days
└── Status: Submitted
```

### 7. Warehouse FEFO & Expiry Alerts
```
Quality Review: QMR-EXPIRY-ALERT-2024-11
├── Type: Expiry Alert Review
├── Period: November 2024
├── Report Generated: 2024-11-01
├── Near-Expiry Batches (30-60 days):
│   ├── MCHP-2024-001: Expiry 2024-12-10 (39 days) - Qty: 500kg
│   ├── MCHP-2024-002: Expiry 2024-12-15 (44 days) - Qty: 300kg
│   └── MCHP-2024-003: Expiry 2025-01-05 (65 days) - Qty: 800kg
├── Actions:
│   ├── Priority dispatch for MCHP-2024-001, 002
│   ├── Sales promotion for near-expiry stock
│   └   No write-off needed (all >30 days)
├── Expired/Quarantine: NONE
├── FEFO Compliance: 100% (WMS enforced)
├── Trend: Improving (Oct: 3 batches, Nov: 3 batches, avg days higher)
├── Status: Reviewed
└── DocStatus: Submitted
```

---

## Data Requirements

### Master Data
```yaml
# items.csv:
- Potato Chips - Masala 50g: shelf_life=180, batch_tracking=1

# Warehouse:
- FEFO enabled warehouse (Finished Goods)
```

### Cache Keys
```python
# 08_operations.py:
self.ctx.cache_set("qi_parameters_outgoing", [
    ("Sensory (Hedonic 9-pt)", 6.0, 9.0),
    ("Peroxide Value (meq/kg)", 0, 5),
    ("Free Fatty Acids (%)", 0, 0.5),
    ("Moisture (%)", 1.5, 2.5),
    ("Water Activity (aw)", 0, 0.5),
    ("APC (CFU/g)", 0, 10000),
    ("Yeast & Mold (CFU/g)", 0, 100),
    ("Color L*", 55, 65),
    ("Color a*", 5, 12),
    ("Color b*", 25, 35),
    ("Package Integrity", "Pass", "Fail"),
])

# 20_quality_procedure.py:
self.ctx.cache_set("quality_procedure_names", [
    "Shelf-Life Protocol", "Shelf-Life Testing Procedure",
    "Arrhenius Modeling Procedure", "Expiry Alert Procedure"
])

# 11_employees.py:
self.ctx.cache_set("employee_names", [
    "R&D Lead", "Sensory Panelist", "Micro Analyst",
    "Chemist (Peroxide/FFA)", "QA Manager", "Plant Manager",
    "Warehouse Manager"
])
```

---

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| 1 | Study protocol with accelerated + real-time | SL-PROTOCOL-MASALA-2024 |
| 2 | 3 study batches with staggered production | WO-SL-001/002/003 |
| 3 | Pull point QIs at priority 230 | QI-OUT-SL-XXX-T# (accel & real) |
| 4 | Accelerated data shows failure at ~5 months | Peroxide >5, Sensory <6 at Week 6 |
| 5 | Real-time data supports 180 days at 6 months | All params in spec at Month 6 |
| 6 | Shelf-Life Report at priority 235 | QMR-SL-MASALA-2024 with Arrhenius modeling |
| 7 | Statistical CI below limits at 180 days | 95% CI for peroxide/sensory |
| 8 | Commercial batches have expiry dates | MCHP-2024-005 expiry 2025-02-11 |
| 9 | Expiry Alert Review monthly | QMR-EXPIRY-ALERT-2024-11 |
| 10 | FEFO warehouse execution | WMS enforces FEFO, 100% compliance |
| 11 | DocStatus equal distribution | All docs have mix |

---

## New/Updated Seeders

| Priority | File | Status |
|----------|------|--------|
| 230 | `demostackkit/seeders/02_transactions/230_outgoing_quality_inspections.py` | **Shared** - Shelf-life pull point parameters |
| 235 | `demostackkit/seeders/02_transactions/235_quality_reviews.py` | **Shared** - Shelf-Life Report, Expiry Alert Review types |

---

## Unit Tests

```python
def test_scenario_9_shelf_life_expiry():
    """Verify Protocol → Study batches → Pull points → Report → Expiry → FEFO → Alerts."""
    # 1. Protocol with accelerated (35°C) + real-time (25°C) design
    # 2. 3 study batches, staggered 1 week apart
    # 3. Accelerated pull points: T0, 1W, 2W, 3W, 4W, 6W
    # 4. Real-time pull points: T0, 1M, 2M, 3M, 6M (ongoing)
    # 5. Accelerated failure at ~5 months (peroxide, sensory)
    # 6. Real-time PASS at 6 months, trending to 180 days
    # 7. Shelf-Life Report: Arrhenius + statistics → 180 days confirmed
    # 8. Commercial batches get 180-day expiry from production date
    # 9. Monthly Expiry Alert Review identifies near-expiry batches
    # 10. FEFO warehouse compliance 100%
```

---

## Demo Talking Points

1. **"Science, not guesswork"** - Arrhenius modeling + real-time confirmation
2. **"Accelerated = early warning"** - Fail at 5 months accelerated = safe at 6 real
3. **"Three batches = statistical validity"** - Not n=1, proper CI calculation
4. **"Peroxide is the clock"** - Lipid oxidation drives shelf-life in fried snacks
5. **"Sensory is the consumer voice"** - Hedonic scale, not just chemical
6. **"FEFO = money"** - No write-offs, priority dispatch, promo for near-expiry
7. **"Monthly alerts = proactive"** - 30-60 day window = time to act
8. **"Re-validate on change"** - Process/RM change triggers study review

---

## Traceability Validation Steps

### Forward Traceability (Study Protocol → Commercial Expiry)
```
1. Shelf-Life Protocol: SL-PROTOCOL-MASALA-2024
   → Design: Accelerated (35°C/75% RH) + Real-Time (25°C/60% RH)
   → 3 Study Batches: MCHP-2024-S01, S02, S03 (staggered 1 week)
   → Parameters: Sensory, Peroxide, FFA, Moisture, aw, Micro, Color, Package
   
2. Study Batches Production:
   → WO-SL-001 (S01): 2024-01-15, T0 QI PASS
   → WO-SL-002 (S02): 2024-01-22, T0 QI PASS
   → WO-SL-003 (S03): 2024-01-29, T0 QI PASS
   
3. Pull Point Testing (Outgoing QC - Priority 230):
   → Accelerated: T0, 1W, 2W, 3W, 4W, 6W (≈ 0, 1, 2, 3, 4, 6 months)
   → Real-Time: T0, 1M, 2M, 3M, 6M (ongoing to 9M)
   → Each QI linked to batch, time point, conditions
   
4. Accelerated Results (S01):
   → Week 4 (≈4 months): Peroxide 6.8 ❌ (limit 5), Sensory 6.5 ⚠️ (limit 6)
   → Week 6 (≈6 months): Peroxide 12.5 ❌, Sensory 5.2 ❌ → FAIL at ~5 months
   
5. Real-Time Results (S01):
   → Month 3: All PASS
   → Month 6: All PASS (Peroxide 4.2, Sensory 6.8)
   → Ongoing to Month 9
   
6. Shelf-Life Report: QMR-SL-MASALA-2024
   → Arrhenius Modeling: Ea=85 kJ/mol, k=0.023 week⁻¹ at 35°C
   → Predicted at 25°C: 180 days to 5 meq/kg limit
   → Sensory: Linear decline, 6.0 at ~170 days
   → Conservative model: 165 days
   → Statistics: 95% CI at 180 days - Peroxide 4.8±0.6, Sensory 6.5±0.4
   → Recommendation: 180 DAYS CONFIRMED
   → Conditions: Continue real-time, monitor peroxide quarterly, monthly sensory
   
7. Commercial Production with Expiry:
   → WO-COMM-005 (MCHP-2024-005): Prod 2024-08-15, Expiry 2025-02-11 (180 days)
   → Outgoing QI: QI-OUT-C05 PASS
   → Delivery Note: DN-2024-055 with expiry printed on label
   → Days remaining at ship: 175 days
```

### Backward Traceability (Customer Complaint → Study Data)
```
1. Start from Customer Complaint: "Rancid flavor in Masala Chips batch MCHP-2024-005"
   → Sales Invoice → Delivery Note DN-2024-055
   → Batch: MCHP-2024-005 (Expiry 2025-02-11, Prod 2024-08-15)
   → Outgoing QI: QI-OUT-C05 (Peroxide 2.1, Sensory 8.2 - PASS at release)
   → Work Order: WO-COMM-005 (Validated process)
   → Shelf-Life Report: QMR-SL-MASALA-2024 (180 days confirmed)
   → Study Batches: MCHP-2024-S01/S02/S03
   → Real-Time Data: Month 6 all PASS, trending to 180 days
   → Accelerated Data: Failure at ~5 months (validates model conservatism)
   → Root Cause Investigation:
       → Check storage conditions (customer warehouse temp?)
       → Check peroxide trend on production (quarterly monitoring)
       → Check sensory panel data (monthly for first year)
       → Verify package integrity (headspace O2)
```

### Mass Balance Verification
```
Study Material:
├── 3 Study Batches × 500kg = 1,500kg produced
├── Pull Point Sampling (Accelerated):
│   ├── 6 time points × 3 batches = 18 QIs
│   ├── ~2kg per QI = 36kg consumed in testing
├── Pull Point Sampling (Real-Time):
│   ├── 5 time points × 3 batches = 15 QIs (ongoing)
│   ├── ~2kg per QI = 30kg (to be consumed)
├── Remaining Study Stock: ~1,434kg (quarantined, not for sale)
└── Commercial Production:
    ├── WO-COMM-005: 2,000kg (MCHP-2024-005)
    ├── Shipped: 1,800kg (DN-2024-055)
    ├── In Stock: 200kg
    └── Expiry: 2025-02-11

Expiry Alert Review (Nov 2024):
├── MCHP-2024-001: Expiry 2024-12-10 (39 days) - 500kg
├── MCHP-2024-002: Expiry 2024-12-15 (44 days) - 300kg
├── MCHP-2024-003: Expiry 2025-01-05 (65 days) - 800kg
└── Actions: Priority dispatch, sales promo, no write-off
FEFO Compliance: 100%

✅ MASS BALANCE CLOSED (Study + Commercial tracked separately)
```

### Audit Trail Verification
```
Every document has:
✅ Creation timestamp (automatic)
✅ Modified timestamp (automatic)
✅ Owner/User (who created)
✅ DocStatus (Draft/Submitted/Cancelled)
✅ Amendment history (Protocol versions, Report revisions)
✅ Print history (who printed when)
✅ Versioning (Item master shelf_life=180 set after report approval)
✅ Complete chain: Protocol → Study WOs → Pull Point QIs → Report → Commercial WOs → Expiry Dates → FEFO → Alerts
✅ Lab reports attached to each QI (Peroxide, FFA, Micro, Sensory)
✅ Statistical analysis files attached to Shelf-Life Report
```

### CAPA Traceability
```
Study Finding: Accelerated failure at ~5 months (Peroxide >5, Sensory <6)
├── Root Cause: Lipid oxidation kinetics (Ea=85 kJ/mol) - inherent to fried product
├── Not a "defect" - expected behavior, modeled conservatively
├── Preventive Actions (Built into Protocol):
│   ├── Conservative model: 165 days vs 180 days predicted
│   ├── Real-time confirmation required before commercial expiry set
│   ├── Quarterly peroxide monitoring on production
│   ├── Monthly sensory panel for first year
│   └── Re-validation trigger: Process/RM change
├── Effectiveness Check: 
│   ├── Commercial batch MCHP-2024-005 at 3 months: Peroxide 3.2, Sensory 7.8 (on track)
│   ├── Expiry Alert Review: No expired stock, FEFO 100%
│   └── Next: 9-month real-time data review
└── Continuous Improvement:
    ├── Antioxidant optimization study (R&D)
    ├── Packaging O2 barrier evaluation
    └── Seasonal oil quality impact assessment
```

### Financial Traceability
```
Shelf-Life Program Investment:
├── Study Protocol Development: ₹50,000
├── Study Batches (3 × 500kg):
│   ├── Production cost: 1,500kg × ₹200/kg = ₹3,00,000
│   ├── Accelerated QIs (18): 18 × ₹15,000 = ₹2,70,000
│   ├── Real-Time QIs (15 to date): 15 × ₹15,000 = ₹2,25,000
│   └── Remaining Real-Time (to 9M): ~₹1,50,000
├── Statistical Analysis & Report: ₹1,00,000
├── Ongoing Monitoring:
│   ├── Quarterly peroxide (production): ₹50,000/year
│   ├── Monthly sensory (year 1): ₹1,20,000
│   └── Expiry Alert System (WMS): ₹2,00,000
├── Total Program Cost: ~₹14,15,000

Value Delivered:
├── Confident 180-day expiry (vs conservative 120-day guess) = 60 extra days sales
├── 2000kg/month × 60 days = 4,000kg additional sales window
├── Revenue: 4,000kg × ₹300/kg = ₹12,00,000/month extra
├── FEFO = Zero write-offs (savings: ~₹5,00,000/year vs FIFO)
├── Expiry Alerts = Proactive promo vs distress sale (savings: ~₹3,00,000/year)
└── ROI: (₹20,00,000/year benefits) / (₹14,15,000 investment) = 1.4x Year 1, >5x Year 2+

→ Tracked via: Project accounting for study, Expense Claims for QIs, WMS reports for FEFO/Alerts
```