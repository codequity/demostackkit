# Scenario 10: Multi-Site Production with Centralized QMS

## Business Story
> "Two plants make same product. Show centralized specs, site-specific deviations, corporate QA oversight, and harmonized release."

---

## Demo Objective
Demonstrate **multi-site quality management** - centralized specifications, site-specific operations, corporate QA governance, deviation handling, and harmonized product release across sites.

---

## Seeders Required (Execution Order)

| Priority | Seeder File | Type | Purpose |
|----------|-------------|------|---------|
| 100 | Company/Plant Master | Master | 2 Companies: "SnackCorp North" (Plant A), "SnackCorp South" (Plant B) |
| 100 | Item Master | Master | Same FG "Potato Chips 50g" - shared specs, site BOMs |
| 110 | BOM | Master | Plant A BOM, Plant B BOM (minor RM differences) |
| 215 | Production (Plant A) | Transaction | WO at Plant A - standard run |
| 215 | Production (Plant B) | Transaction | WO at Plant B - with deviation |
| **217** | **In-Process QC (Shared)** | **Transaction** | **Both sites: In-Process QI on critical params** |
| **230** | **Outgoing QC (Shared)** | **Transaction** | **Both sites: Outgoing QI per central spec** |
| **232** | **Non Conformance (Shared)** | **Transaction** | **Plant B: Deviation - seasoning drum speed variance** |
| **233** | **Quality Action (Shared)** | **Transaction** | **CA: Plant B fix; PA: Corporate spec harmonization** |
| **235** | **Quality Review (Shared)** | **Transaction** | **Corporate QA Review: Multi-site trend, harmonization** |
| 221 | Sales Invoice | Transaction | Both sites ship to same customer (FreshMart) |
| 230 | Outgoing QC (Shared) | Transaction | Pre-shipment: Corporate release authorization |

---

## Demo Script (Click Path)

### 1. Multi-Site Master Data
```
Company: SnackCorp North (Plant A - Primary)
├── Abbreviation: SCN
├── Plant: North Plant (Pune)
├── License: FSSAI Central License
├── Certifications: FSSC 22000, ISO 22000
└── Warehouse: FG Warehouse North

Company: SnackCorp South (Plant B - Secondary)
├── Abbreviation: SCS
├── Plant: South Plant (Chennai)
├── License: FSSAI Central License
├── Certifications: FSSC 22000, ISO 22000
└── Warehouse: FG Warehouse South

Shared Finished Good: Potato Chips 50g (FG-CHIP-50G)
├── Item Code: FG-CHIP-50G (Same across sites)
├── Central Spec (Corporate QA):
│   ├── Moisture: 1.5-2.5%
│   ├── Oil: 30-35%
│   ├── Salt: 1.3-1.7%
│   ├── Color L*a*b*: 60±5 / 10±3 / 30±5
│   ├── Peroxide: ≤5 meq/kg
│   ├── APC: ≤10,000 CFU/g
│   ├── Sensory: ≥7.0/9
│   └   Shelf Life: 180 days
├── Plant A BOM: Potatoes (Local), Oil (Vendor A), Seasoning (Vendor X)
├── Plant B BOM: Potatoes (Local), Oil (Vendor B), Seasoning (Vendor X)
└── Routing: Same operations, site-specific workstations
```

### 2. Plant A - Standard Production Run
```
Work Order: WO-SCN-2024-045 (Plant A)
├── Company: SnackCorp North
├── Batch: CHP-SCN-2024-045
├── Qty: 2000kg
├── Production Date: 2024-10-15
├── Job Cards: All Completed ✅
├── In-Process QI: QI-IP-SCN-045 (Every 500kg)
│   ├── Check 1: Oil Temp 181°C, Moisture 2.0%, Adhesion 93% ✅
│   ├── Check 2: Oil Temp 180°C, Moisture 2.1%, Adhesion 94% ✅
│   ├── Check 3: Oil Temp 182°C, Moisture 1.9%, Adhesion 92% ✅
│   └── Check 4: Oil Temp 181°C, Moisture 2.0%, Adhesion 93% ✅
├── Outgoing QI: QI-OUT-SCN-045
│   ├── Moisture: 2.0% ✅
│   ├── Oil: 32.5% ✅
│   ├── Salt: 1.5% ✅
│   ├── Color: 61/9/31 ✅
│   ├── Peroxide: 2.1 meq/kg ✅
│   ├── APC: 200 CFU/g ✅
│   ├── Sensory: 8.2/9 ✅
│   └   Business Status: ACCEPTED
├── Status: Completed
└── DocStatus: Submitted
```

### 3. Plant B - Production with Deviation
```
Work Order: WO-SCS-2024-032 (Plant B)
├── Company: SnackCorp South
├── Batch: CHP-SCS-2024-032
├── Qty: 2000kg
├── Production Date: 2024-10-15
├── Job Cards:
│   ├── JC-SLICING ✅
│   ├── JC-FRYING ✅
│   ├── JC-SEASONING (Deviation)
│   │   ├── In-Process QI: QI-IP-SCS-032
│   │   │   ├── Check 1 (500kg): Drum Speed 28 RPM (Spec: 21-25) ❌
│   │   │   ├── Check 2 (1000kg): Drum Speed 27 RPM ❌
│   │   │   ├── Check 3 (1500kg): Drum Speed 26 RPM ❌
│   │   │   ├── Adhesion: 85% (Spec: ≥90%) ❌
│   │   │   └── Distribution CV: 15% (Spec: ≤10%) ❌
│   │   ├── Operator Action: Adjusted to 24 RPM at 1500kg
│   │   │   ├── Check 4 (2000kg): Drum Speed 24 RPM ✅
│   │   │   ├── Adhesion: 91% ✅
│   │   │   └── Distribution CV: 9% ✅
│   │   └── Affected Qty: ~1500kg (first 3 checks)
│   ├── JC-COOLING ✅
│   └── JC-PACKING ✅
├── Outgoing QI: QI-OUT-SCS-032
│   ├── Moisture: 2.1% ✅
│   ├── Oil: 33.0% ✅
│   ├── Salt: 1.6% ✅
│   ├── Color: 60/10/32 ✅
│   ├── Peroxide: 2.3 meq/kg ✅
│   ├── APC: 300 CFU/g ✅
│   ├── Sensory: 7.5/9 ✅
│   ├── Adhesion (composite): 88% ❌ (FAIL - central spec)
│   └── Business Status: REJECTED
├── Status: Completed (On Quality Hold)
└── DocStatus: Submitted
```

### 4. Non-Conformance - Site Deviation
```
Non Conformance: NC-2024-MULTI-001
├── Subject: "Plant B seasoning drum speed deviation - Batch CHP-SCS-2024-032"
├── Type: Process Deviation (Multi-Site)
├── Severity: Major
├── Site: SnackCorp South (Plant B)
├── Source: In-Process QI QI-IP-SCS-032 + Outgoing QI QI-OUT-SCS-032
├── Process Owner: Plant B QA Manager
├── Corporate QA: Notified (Centralized QMS)
├── Details: "Seasoning drum ran at 26-28 RPM (spec 21-25) for first 1500kg. Adhesion 85%, Distribution CV 15%. Corrected at 1500kg to 24 RPM. Composite sample adhesion 88% fails central spec ≥90%. 1500kg affected."
├── Root Cause (Plant B):
│   ├── 1. Why high speed? → Operator set per old parameter sheet (v1.2)
│   ├── 2. Why old sheet? → Parameter update v1.3 not deployed to Plant B
│   ├── 3. Why not deployed? → No corporate parameter management system
│   └── 4. Why? → Plant A updated, Plant B not in distribution list
├── Corrective Action: QA-CA-MULTI-001
├── Preventive Action: QA-PA-MULTI-001
└── DocStatus: Submitted
```

### 5. Corrective Action - Plant B Containment
```
Quality Action: QA-CA-MULTI-001
├── Type: Corrective
├── Linked NC: NC-2024-MULTI-001
├── Responsible: Plant B QA Manager / Production Manager
├── Target: 2024-10-25 (10 days)
├── Actions:
│   ├── 1. Quarantine: 1500kg affected (CHP-SCS-2024-032-A)
│   ├── 2. Rework: Re-season affected 1500kg at correct speed (New batch CHP-SCS-2024-032-R)
│   ├── 3. Rework QI: QI-IP-SCS-032-R - Adhesion 93%, CV 8% ✅
│   ├── 4. Rework Outgoing: QI-OUT-SCS-032-R - ALL PASS ✅
│   ├── 5. Good 500kg (CHP-SCS-2024-032-B): Separate lot, Outgoing QI PASSED ✅
│   ├── 6. Operator retraining on current parameters
│   └── 7. Parameter sheet v1.3 posted at Plant B seasoning station
├── Verification: Both reworked & good lots PASS central spec
├── Financial: Rework cost ₹45K, 2 days delay
├── Status: Completed
└── DocStatus: Submitted
```

### 6. Preventive Action - Corporate Harmonization
```
Quality Action: QA-PA-MULTI-001
├── Type: Preventive
├── Linked NC: NC-2024-MULTI-001
├── Responsible: Corporate QA Director / IT
├── Target: 2025-01-31 (90 days)
├── Actions:
│   ├── 1. ERPNext Central Parameter Master: Single source for all sites
│   ├── 2. Auto-deploy: Parameter change → Push to all site workstations
│   ├── 3. Version control: Parameter sheets with effective dates, site acknowledgment
│   ├── 4. Deviation alert: In-Process QI auto-flags if param outside central spec
│   ├── 5. Monthly Corporate QA Review: Multi-site trend analysis
│   ├── 6. Annual Parameter Harmonization Audit: All sites vs. central
│   └── 7. Training: "One Spec, Many Sites" for all QA/Production
├── Effectiveness: Zero parameter deviation in 12 months
├── Status: In Progress
└── DocStatus: Submitted
```

### 7. Corporate QA Review - Multi-Site Governance
```
Quality Review: QMR-CORP-2024-Q4
├── Type: Corporate QA Review (Multi-Site)
├── Period: Q4 2024
├── Sites: SnackCorp North (Plant A), SnackCorp South (Plant B)
├── Status: Submitted
├── Agenda:
│   ├── Site Performance Dashboard:
│   │   ├── Plant A: 12 WOs, 0 NCs, 100% OQ pass, Avg adhesion 93%
│   │   ├── Plant B: 10 WOs, 1 NC (this), 90% OQ pass, Avg adhesion 91%
│   ├── Multi-Site Trend Analysis:
│   │   ├── Adhesion: Plant A stable, Plant B improving post-CA
│   │   ├── Peroxide: Both sites <3 meq/kg
│   │   ├── Sensory: Both sites >7.5
│   ├── NC-2024-MULTI-001: CA Verified ✅, PA In Progress (ERPNext module 40%)
│   ├── Parameter Harmonization Status:
│   │   ├── Central Parameter Master: 85% parameters migrated
│   │   ├── Site Acknowledgment: Plant A 100%, Plant B 75%
│   │   └── Auto-deploy: Development complete, UAT in progress
│   ├── Customer Feedback: FreshMart - "Consistent quality both plants" ✅
│   └── Regulatory: Both sites FSSC 22000 surveillance audit PASS
├── Decisions:
│   ├── Accelerate Central Parameter Master Go-Live: 2024-12-15
│   ├── Plant B: Additional QA resource for parameter deployment
│   ├── Corporate QA: Monthly multi-site trend report (automated)
│   └── Next Review: 2025-Q1 (PA effectiveness verification)
└── DocStatus: Submitted
```

### 8. Harmonized Release - Same Customer, Both Sites
```
Sales Invoice: SINV-SCN-2024-088 (Plant A)
├── Company: SnackCorp North
├── Customer: FreshMart Retail
├── Batch: CHP-SCN-2024-045
├── Qty: 2000kg
├── Corporate Release: QA-CORP-REL-2024-045 (Auto-approved: OQ PASS)
└── Status: Submitted

Sales Invoice: SINV-SCS-2024-062 (Plant B)
├── Company: SnackCorp South
├── Customer: FreshMart Retail
├── Batch: CHP-SCS-2024-032-R (Reworked) + CHP-SCS-2024-032-B (Good)
├── Qty: 2000kg
├── Corporate Release: QA-CORP-REL-2024-032 (Manual: NC history reviewed)
│   ├── Reviewed by: Corporate QA Director
│   ├── CA Verification: QA-CA-MULTI-001 completed
│   ├── Rework QI: PASSED
│   └── Release: APPROVED
└── Status: Submitted

Customer Feedback: CFB-2024-022 (FreshMart)
├── Type: Feedback (Positive)
├── Comment: "Oct delivery from both Pune & Chennai - consistent quality, no consumer complaints. Keep it up!"
├── Linked Batches: CHP-SCN-2024-045, CHP-SCS-2024-032-R, CHP-SCS-2024-032-B
└── DocStatus: Submitted
```

---

## Data Requirements

### Master Data
```yaml
# 03_company_master.py:
- SnackCorp North (SCN): Plant A - Pune
- SnackCorp South (SCS): Plant B - Chennai

# items.csv:
- Potato Chips 50g (FG-CHIP-50G): Shared across companies

# BOMs:
- BOM-CHIP-50G-SCN (Plant A)
- BOM-CHIP-50G-SCS (Plant B)

# 08_operations.py:
- Central spec parameters (used by both sites)
- Site-specific workstations
```

### Cache Keys
```python
# 03_company_master.py:
self.ctx.cache_set("company_names", ["SnackCorp North", "SnackCorp South"])
self.ctx.cache_set("company_abbr", {"SnackCorp North": "SCN", "SnackCorp South": "SCS"})
self.ctx.cache_set("company_plant", {"SnackCorp North": "North Plant", "SnackCorp South": "South Plant"})

# 08_operations.py:
self.ctx.cache_set("qi_parameters_in_process", [
    ("Oil Temperature (°C)", 175, 185),
    ("Product Moisture (%)", 1.5, 2.5),
    ("Seasoning Drum Speed (RPM)", 21, 25),  # CENTRAL SPEC
    ("Seasoning Adhesion (%)", 90, 100),      # CENTRAL SPEC
    ("Seasoning Distribution CV (%)", 0, 10), # CENTRAL SPEC
])

self.ctx.cache_set("qi_parameters_outgoing", [
    ("Moisture (%)", 1.5, 2.5),
    ("Oil Content (%)", 30, 35),
    ("Salt (%)", 1.3, 1.7),
    ("Color L*", 55, 65),
    ("Color a*", 7, 13),
    ("Color b*", 25, 35),
    ("Peroxide Value (meq/kg)", 0, 5),
    ("APC (CFU/g)", 0, 10000),
    ("Sensory (Hedonic 9-pt)", 7.0, 9.0),
    ("Seasoning Adhesion (%)", 90, 100), # CENTRAL SPEC
])

# 11_employees.py:
self.ctx.cache_set("employee_names", [
    "Corporate QA Director", "Plant A QA Manager", "Plant B QA Manager",
    "Plant A Production Manager", "Plant B Production Manager",
    "Plant A Operator", "Plant B Operator", "FreshMart Quality Manager"
])

# 20_quality_procedure.py:
self.ctx.cache_set("quality_procedure_names", [
    "Corporate QA Review Procedure", "Parameter Management Procedure",
    "Multi-Site Deviation Procedure", "Harmonized Release Procedure"
])
```

---

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| 1 | Two companies (sites) created | SnackCorp North, SnackCorp South |
| 2 | Same FG item shared across sites | FG-CHIP-50G with central spec |
| 3 | Site-specific BOMs | BOM-CHIP-50G-SCN, BOM-CHIP-50G-SCS |
| 4 | Plant A standard run, all pass | WO-SCN-2024-045, QI-OUT-SCN-045 PASS |
| 5 | Plant B deviation detected in-process | QI-IP-SCS-032: Drum speed 26-28 RPM |
| 6 | In-Process QI at priority 217 (shared) | Both sites use shared seeder |
| 7 | Outgoing QI at priority 230 (shared) | Both sites use central spec |
| 8 | Plant B OQ fails on central adhesion spec | QI-OUT-SCS-032: Adhesion 88% FAIL |
| 9 | NC with multi-site context | NC-2024-MULTI-001, site=Plant B, corporate notified |
| 10 | Root cause: parameter management gap | 5-Why → no central parameter system |
| 11 | CA: Rework + retraining + param sheet | QA-CA-MULTI-001 |
| 12 | PA: Central Parameter Master in ERPNext | QA-PA-MULTI-001 |
| 13 | Corporate QA Review at priority 235 | QMR-CORP-2024-Q4 |
| 14 | Harmonized release: both sites to same customer | SINV-SCN-088, SINV-SCS-062 |
| 15 | Corporate release authorization | QA-CORP-REL-2024-032 manual review |
| 16 | Customer confirms consistency | CFB-2024-022 positive |
| 17 | DocStatus equal distribution | All docs have mix |

---

## New/Updated Seeders

| Priority | File | Status |
|----------|------|--------|
| 217 | `demostackkit/seeders/02_transactions/217_in_process_quality_inspections.py` | **Shared** - Central spec params, site context |
| 230 | `demostackkit/seeders/02_transactions/230_outgoing_quality_inspections.py` | **Shared** - Central spec, adhesion parameter |
| 232 | `demostackkit/seeders/02_transactions/232_non_conformances.py` | **Shared** - Multi-site NC, corporate notification |
| 233 | `demostackkit/seeders/02_transactions/233_quality_actions.py` | **Shared** - Site CA, Corporate PA |
| 235 | `demostackkit/seeders/02_transactions/235_quality_reviews.py` | **Shared** - Corporate QA Review type |

---

## Unit Tests

```python
def test_scenario_10_multi_site_qms():
    """Verify 2 sites → Shared spec → Site deviation → Corporate oversight → Harmonized release."""
    # 1. Two companies created with shared FG item
    # 2. Central spec in cache used by both sites' QI seeders
    # 3. Plant A: Standard run, all In-Process + Outgoing PASS
    # 4. Plant B: In-Process detects drum speed deviation (26-28 vs 21-25)
    # 5. Plant B: Outgoing FAILS on central adhesion spec (88% < 90%)
    # 6. NC created with site=Plant B, corporate notified
    # 7. Root cause: Parameter management gap (Plant A updated, Plant B not)
    # 8. CA: Rework affected qty, retraining, param sheet posted
    # 9. PA: Central Parameter Master in ERPNext, auto-deploy, version control
    # 10. Corporate QA Review: Multi-site dashboard, PA progress, decisions
    # 11. Both sites ship to same customer with corporate release auth
    # 12. Customer feedback confirms consistency
```

---

## Demo Talking Points

1. **"One Spec, Many Sites"** - Central spec, local execution
2. **"In-Process QI catches it"** - Drum speed deviation caught at 500kg, not 2000kg
3. **"Corporate QA = Governance, not Police"** - Review trends, drive harmonization
4. **"Parameter drift = System gap"** - Not operator error, deployment failure
5. **"Rework with traceability"** - Affected 1500kg → rework → new batch → verified
6. **"Harmonized Release"** - Corporate sign-off ensures same standard both sites
7. **"Customer doesn't care which plant"** - FreshMart sees consistent quality
8. **"ERPNext as Single Source of Truth"** - Central Parameter Master eliminates drift
9. **"Multi-site trend = Early warning"** - Plant B adhesion trending down → action
10. **"FSSC 22000 multi-site"** - Corporate QA Review = Management Review requirement

---

## Traceability Validation Steps

### Forward Traceability (Central Spec → Site Release)
```
1. Central Specification (Corporate QA):
   → Quality Procedure: QP-CORP-SPEC-001 v1.3 (Effective 2024-10-01)
   → Parameters: Drum Speed 21-25 RPM, Adhesion ≥90%, Distribution CV ≤10%
   → Deployed to: Plant A (Pune), Plant B (Chennai)
   → Acknowledgment: Plant A ✅ 2024-10-01, Plant B ❌ (missed distribution)
   
2. Plant A - Standard Run:
   → Work Order: WO-SCN-2024-045 (Batch CHP-SCN-2024-045)
   → In-Process QI: QI-IP-SCN-045 (4 checks @ 500kg intervals)
   │   ├── Check 1: Drum 24 RPM, Adhesion 93%, CV 8% ✅
   │   ├── Check 2: Drum 24 RPM, Adhesion 94%, CV 7% ✅
   │   ├── Check 3: Drum 24 RPM, Adhesion 92%, CV 9% ✅
   │   └── Check 4: Drum 24 RPM, Adhesion 93%, CV 8% ✅
   → Outgoing QI: QI-OUT-SCN-045 (All 10 params PASS)
   │   ├── Adhesion 93% ✅ (spec ≥90%)
   │   └── Business Status: ACCEPTED
   → Corporate Release: QA-CORP-REL-2024-045 (Auto: OQ PASS)
   
3. Plant B - Deviation Run:
   → Work Order: WO-SCS-2024-032 (Batch CHP-SCS-2024-032)
   → In-Process QI: QI-IP-SCS-032 (4 checks @ 500kg intervals)
   │   ├── Check 1 (500kg): Drum 28 RPM ❌, Adhesion 85% ❌, CV 15% ❌
   │   ├── Check 2 (1000kg): Drum 27 RPM ❌, Adhesion 86% ❌, CV 14% ❌
   │   ├── Check 3 (1500kg): Drum 26 RPM ❌, Adhesion 87% ❌, CV 12% ❌
   │   └── Check 4 (2000kg): Drum 24 RPM ✅, Adhesion 91% ✅, CV 9% ✅
   → Affected: First 1500kg (3 checks failed)
   → Outgoing QI: QI-OUT-SCS-032 (Composite sample)
   │   ├── Adhesion 88% ❌ (spec ≥90%) - FAILS CENTRAL SPEC
   │   └── Business Status: REJECTED
   → Corporate Release: QA-CORP-REL-2024-032 (Manual review required)
```

### Backward Traceability (Customer Feedback → Root Cause)
```
1. Start from Customer Feedback: CFB-2024-022 (FreshMart)
   → "Consistent quality, no consumer complaints" (Positive)
   → Linked Batches: CHP-SCN-2024-045, CHP-SCS-2024-032-R, CHP-SCS-2024-032-B
   → Sales Invoices: SINV-SCN-2024-088, SINV-SCS-2024-062
   
2. Trace Plant B Reworked Batch (CHP-SCS-2024-032-R):
   → SINV-SCS-2024-062 → DN-SCS-2024-062
   → Rework WO: WO-SCS-2024-032-R (Batch CHP-SCS-2024-032-R)
   → Rework In-Process QI: QI-IP-SCS-032-R (Adhesion 93%, CV 8% ✅)
   → Rework Outgoing QI: QI-OUT-SCS-032-R (ALL PASS ✅)
   → Corrective Action: QA-CA-MULTI-001 (Verified)
   
3. Trace Plant B Good Batch (CHP-SCS-2024-032-B):
   → Last 500kg from original WO-SCS-2024-032 (after drum speed fix)
   → Outgoing QI: QI-OUT-SCS-032-B (Separate lot, PASS ✅)
   
4. Trace Original Deviation:
   → NC-2024-MULTI-001 (Multi-site NC)
   → In-Process QI: QI-IP-SCS-032 (Checks 1-3 failed)
   → Root Cause (5-Why):
       1. Why high speed? → Operator used old param sheet v1.2
       2. Why old sheet? → v1.3 not deployed to Plant B
       3. Why not deployed? → No corporate parameter management system
       4. Why? → Plant A updated, Plant B not in distribution list
       5. Why? → No centralized parameter master with auto-deploy
   
5. Trace Preventive Action:
   → QA-PA-MULTI-001: Central Parameter Master in ERPNext
   → Corporate QA Review: QMR-CORP-2024-Q4 (PA progress 40%)
```

### Mass Balance Verification
```
Plant A (Standard):
├── WO-SCN-2024-045: 2,000kg planned
├── Good Production: 2,000kg (no deviation)
├── Outgoing QI Sample: ~5kg (composite)
├── Shipped: 2,000kg (SINV-SCN-2024-088)
├── Waste/Scrap: 0kg
└── Yield: 100%

Plant B (Deviation + Rework):
├── WO-SCS-2024-032: 2,000kg planned
├── Deviation Segment (0-1500kg):
│   ├── Affected: 1,500kg (quarantined as CHP-SCS-2024-032-A)
│   ├── In-Process Samples: 3 × ~2kg = 6kg
│   └── Rework WO: WO-SCS-2024-032-R (1,500kg re-seasoned)
│       ├── Rework Input: 1,500kg (quarantined)
│       ├── Rework QI Sample: ~5kg
│       ├── Rework Output: 1,490kg (CHP-SCS-2024-032-R, 10kg loss)
│       └── Rework Outgoing QI: PASS
├── Good Segment (1500-2000kg):
│   ├── Good Production: 500kg (CHP-SCS-2024-032-B)
│   ├── Outgoing QI Sample: ~2kg
│   └── Outgoing QI: PASS
├── Shipped: 2,000kg (1,490kg reworked + 500kg good = 1,990kg, 10kg QI samples)
├── Total Loss: 10kg (0.5% - QI samples)
└── Yield: 99.5%

Corporate Consolidated (FreshMart Delivery):
├── From Plant A: 2,000kg (CHP-SCN-2024-045)
├── From Plant B: 2,000kg (CHP-SCS-2024-032-R + CHP-SCS-2024-032-B)
├── Total Delivered: 4,000kg
└── Customer Feedback: Positive (Consistent quality)

✅ MASS BALANCE CLOSED (Both sites tracked, rework traceable)
```

### Audit Trail Verification
```
Multi-Site Document Chain (All DocStatus = Submitted unless noted):
✅ QP-CORP-SPEC-001 v1.3: Creation 2024-10-01, Owner: Corporate QA Director
✅ WO-SCN-2024-045: Creation 2024-10-15, Plant A QA Manager, Status: Completed
✅ QI-IP-SCN-045 (4 checks): Auto-linked to WO, timestamps sequential
✅ QI-OUT-SCN-045: Linked to WO, Business Status: ACCEPTED
✅ QA-CORP-REL-2024-045: Auto-release (rule: OQ PASS → Auto)
✅ SINV-SCN-2024-088: Linked to DN, Batch CHP-SCN-2024-045

✅ WO-SCS-2024-032: Creation 2024-10-15, Plant B QA Manager, Status: Completed
✅ QI-IP-SCS-032 (4 checks): Check 1-3 FAIL, Check 4 PASS, timestamps show deviation period
✅ QI-OUT-SCS-032: Composite FAIL on adhesion, Business Status: REJECTED
✅ NC-2024-MULTI-001: Created 2024-10-16, Site: Plant B, Corporate Notified
✅ QA-CA-MULTI-001: CA for NC-2024-MULTI-001, Verified 2024-10-25
✅ QA-PA-MULTI-001: PA for NC-2024-MULTI-001, In Progress (target 2025-01-31)
✅ QMR-CORP-2024-Q4: Corporate Review, Multi-site dashboard, PA progress
✅ QA-CORP-REL-2024-032: Manual release (Corporate QA Director reviewed CA, Rework QIs)
✅ SINV-SCS-2024-062: Two batches (Reworked + Good), Corporate Release attached
✅ CFB-2024-022: Customer Feedback, Linked to 3 batches

Audit Trail Features:
✅ All timestamps automatic (creation/modified)
✅ All owners tracked (who created/modified)
✅ DocStatus chain: Draft → Submitted (no Cancelled in this flow)
✅ Amendment history: Param sheet v1.2 → v1.3 (audit log)
✅ Print history: Release authorizations printed
✅ Versioning: Parameter master version control in PA
✅ Complete traceability: Spec → Site Deployment → Production → QI → NC → CA/PA → Review → Release → Customer
```

### CAPA Traceability
```
NC-2024-MULTI-001: Plant B Seasoning Drum Speed Deviation
├── Root Cause (Verified in CA):
│   └── System Gap: No Central Parameter Master → Plant B on v1.2, Plant A on v1.3
│
├── Corrective Action: QA-CA-MULTI-001 (Site: Plant B)
│   ├── Containment: 1,500kg quarantined (CHP-SCS-2024-032-A)
│   ├── Rework: Re-seasoned at 24 RPM → CHP-SCS-2024-032-R
│   ├── Verification: QI-IP-SCS-032-R (Adhesion 93%, CV 8% ✅)
│   ├── Verification: QI-OUT-SCS-032-R (ALL PASS ✅)
│   ├── Good 500kg: Separate lot CHP-SCS-2024-032-B (OQ PASS ✅)
│   ├── Training: Operators retrained on v1.3 parameters
│   ├── Deployment: v1.3 param sheet posted at seasoning station
│   ├── Financial: ₹45K rework cost, 2 days delay
│   └── Status: COMPLETED (Verified in QMR-CORP-2024-Q4)
│
├── Preventive Action: QA-PA-MULTI-001 (Corporate)
│   ├── 1. Central Parameter Master (ERPNext): Single source, version controlled
│   ├── 2. Auto-Deploy: Change → Push to all site workstations
│   ├── 3. Version Control: Effective dates, site acknowledgment required
│   ├── 4. Deviation Alert: In-Process QI auto-flags param outside central spec
│   ├── 5. Monthly Corporate QA Review: Multi-site trend analysis (automated)
│   ├── 6. Annual Harmonization Audit: All sites vs central (scheduled)
│   ├── 7. Training: "One Spec, Many Sites" program
│   ├── Target: 2025-01-31 (90 days)
│   ├── Effectiveness Metric: Zero parameter deviations in 12 months
│   ├── Progress: 40% (QMR-CORP-2024-Q4)
│   └── Status: IN PROGRESS
│
├── Corporate QA Review: QMR-CORP-2024-Q4
│   ├── Site Dashboard: Plant A (0 NCs), Plant B (1 NC - this)
│   ├── Trend: Plant B adhesion improving post-CA
│   ├── PA Progress: 40% (Central Parameter Master in UAT)
│   ├── Decisions: Accelerate Go-Live to 2024-12-15
│   └── Next Review: 2025-Q1 (PA effectiveness verification)
│
└── Effectiveness Verification (Planned 2025-Q1):
    ├── Zero parameter deviations across both sites
    ├── Central Parameter Master live with auto-deploy
    ├── Site acknowledgment 100%
    ├── Monthly trend reports automated
    └── Customer consistency maintained
```

### Financial Traceability
```
Multi-Site QMS Program Costs (Q4 2024):
├── Central Spec Development:
│   ├── Corporate QA time: 40 hrs × ₹2,500 = ₹1,00,000
│   ├── Parameter validation studies: ₹2,00,000
│   └── Documentation: ₹50,000
├── Plant A Deployment (v1.3):
│   ├── QA time: 8 hrs × ₹2,000 = ₹16,000
│   ├── Training: 2 sessions × ₹10,000 = ₹20,000
│   └── Param sheets printing: ₹5,000
├── Plant B Deviation Incident:
│   ├── Rework cost: 1,500kg × ₹30/kg = ₹45,000
│   ├── Production delay: 2 days × ₹25,000/day = ₹50,000
│   ├── QI re-testing: 4 QIs × ₹15,000 = ₹60,000
│   ├── NC/CA/PA admin: 20 hrs × ₹2,500 = ₹50,000
│   └── Training/Deployment: ₹35,000
├── Preventive Action (In Progress):
│   ├── ERPNext Central Parameter Master dev: ₹8,00,000
│   ├── Auto-deploy module: ₹3,00,000
│   ├── Version control/acknowledgment: ₹2,00,000
│   ├── Deviation alert integration: ₹1,50,000
│   ├── Dashboard automation: ₹1,00,000
│   └── Training program: ₹2,00,000
├── Corporate QA Review (Q4):
│   ├── Preparation: 16 hrs × ₹3,000 = ₹48,000
│   ├── Meeting: 8 hrs × 5 people × ₹3,000 = ₹1,20,000
│   └── Reporting: ₹20,000
└── Total Q4 Investment: ~₹24,74,000

Value Delivered / Risk Mitigated:
├── Deviation contained: 1,500kg saved via rework (vs scrap)
│   └── Value: 1,500kg × ₹300/kg = ₹4,50,000 recovered
├── Customer retention: FreshMart positive feedback
│   └── Annual revenue: ~₹2,00,00,000 (both sites)
├── Brand protection: No consumer complaints
├── Regulatory: FSSC 22000 multi-site compliance maintained
├── Preventive ROI (Projected Year 1):
│   ├── Zero parameter deviations → Avoid ~2 incidents/year
│   ├── Savings: 2 × (₹2,40,000 incident cost) = ₹4,80,000/year
│   ├── Faster deployment → 50% reduction in spec change lead time
│   └── PA Investment: ₹17,50,000 → Payback ~3.6 years
└── Ongoing Annual: Corporate QA Review ₹2,00,000, Monitoring ₹3,00,000

→ Tracked via: Project accounting (PA), Cost Centers (Sites), Expense Claims (Rework/Testing), Customer Contract P&L
```