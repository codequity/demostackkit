# Scenario 11: Product Recall (Mock & Actual)

## Business Story
> "Customer reports foreign object in Chilli Chips batch. Within 15 minutes: identify all affected batches, trace to supplier lot, notify distributors, halt shipments, generate recall notices."

---

## Demo Objective
Demonstrate **end-to-end recall execution** - from customer complaint through traceability, scope determination, stakeholder notification, logistics, and effectiveness verification. Shows ERPNext as single source of truth for crisis management.

---

## Seeders Required (Execution Order)

| Priority | Seeder File | Type | Purpose |
|----------|-------------|------|---------|
| 100-110 | Master Data (Items, Suppliers, Customers, BOMs) | Master | Foundation: FG-CHIP-CHI-50G, RM-CHI-POWDER, Supplier: SpiceCo |
| 200-215 | Procurement → Production → Sales (full O2C/P2P) | Transaction | 3 months of transactions across 5 batches |
| **216** | **Incoming QC (Shared)** | **Transaction** | **RM Chili Powder: QI-IN-045 PASS (visual), QI-IN-052 PASS** |
| **217** | **In-Process QC (Shared)** | **Transaction** | **Metal detector checks every 500kg** |
| **230** | **Outgoing QC (Shared)** | **Transaction** | **Final metal detection, weight, seal integrity** |
| **232** | **Non Conformance (Shared)** | **Transaction** | **NC-2024-RECALL-001: Customer foreign object complaint** |
| **233** | **Quality Actions (Shared)** | **Transaction** | **CA: Recall execution; PA: Metal detector upgrade** |
| **234** | **Quality Meetings (Shared)** | **Transaction** | **Recall coordination meeting, effectiveness review** |
| **235** | **Quality Reviews (Shared)** | **Transaction** | **Recall effectiveness review (30/60/90 day)** |
| 221 | Sales Invoices + Delivery Notes | Transaction | Shipped batches to distributors/retailers |
| 223 | Payment Entries | Transaction | Payments for recalled invoices (credit notes) |

---

## Demo Script (Click Path)

### 1. Baseline - Normal Operations (3 Months History)
```
5 Production Batches of Chilli Chips 50g:
├── BATCH-CHI-2024-045 (Aug 15) → Distributor: FreshMart North, South, East
├── BATCH-CHI-2024-048 (Aug 22) → Distributor: FreshMart North, Wholesale Club
├── BATCH-CHI-2024-051 (Aug 29) → Distributor: FreshMart South, Online Direct
├── BATCH-CHI-2024-054 (Sep 5)  → Distributor: FreshMart East, Regional Chain
└── BATCH-CHI-2024-057 (Sep 12) → Distributor: FreshMart All, Export

All batches:
├── Incoming QC: Chili Powder lots SP-2024-089, SP-2024-092, SP-2024-095
├── In-Process: Metal detector PASS every 500kg (threshold 2.0mm Fe)
├── Outgoing: Metal detector PASS, weight 50±2g, seal intact
├── Shipped: DN → SI → Payment collected
└── Status: All SUBMITTED, no NCs
```

### 2. Trigger Event - Customer Complaint
```
Customer Complaint: CC-2024-1015-001 (2024-10-15 14:32)
├── Source: FreshMart North Quality Manager
├── Product: Chilli Chips 50g
├── Batch: BATCH-CHI-2024-048 (from DN-FMN-2024-088)
├── Issue: "Metal fragment ~3mm found in pack by consumer"
├── Consumer: No injury, photo attached
├── Retail Action: Pulled remaining stock from shelves
├── Urgency: HIGH (physical hazard)
└── DocStatus: Submitted
```

### 3. Immediate Traceability (Click: "Trace Batch" from Complaint)
```
Forward Trace (Batch → Customers):
BATCH-CHI-2024-048 (WO-CHI-048, 2000kg)
├── DN-FMN-2024-088 → FreshMart North DC (500kg)
│   ├── DN-FMN-2024-089 → FreshMart Store #101 (100kg)
│   ├── DN-FMN-2024-090 → FreshMart Store #102 (100kg)
│   ├── DN-FMN-2024-091 → FreshMart Store #103 (100kg)
│   ├── DN-FMN-2024-092 → FreshMart Store #104 (100kg)
│   └── DN-FMN-2024-093 → FreshMart Store #105 (100kg)
├── DN-WSC-2024-045 → Wholesale Club DC (800kg)
│   └── 12 stores (auto-linked via customer master)
├── DN-ONL-2024-022 → Online Fulfillment (300kg)
│   └── 247 consumer orders (trackable by order)
└── DN-EXP-2024-011 → Export Consolidator (400kg)
    └── Shipment EXP-2024-045 to UAE (tracking linked)

Backward Trace (Batch → Raw Materials):
WO-CHI-048 (BATCH-CHI-2024-048)
├── RM: Potato (Lot PT-2024-088) - Local farm, QC PASS
├── RM: Oil (Lot OL-2024-045) - Vendor A, QC PASS
├── RM: Chili Powder (Lot SP-2024-092) - SpiceCo ← FOCUS
│   ├── PO-SPC-2024-067 (1000kg)
│   ├── PR-SPC-2024-089 (1000kg received)
│   ├── QI-IN-052: Visual PASS, Metal detector PASS (1.5mm Fe)
│   └── Supplier COA: Metal <1.0mm
├── RM: Salt (Lot ST-2024-033) - QC PASS
└── Packaging: Film (Lot PK-2024-078) - QC PASS
```

### 4. Scope Determination (Recall Committee - 2024-10-15 15:00)
```
Recall Decision: RECALL-2024-001
├── Classification: CLASS I (Physical hazard, potential injury)
├── Scope: BATCH-CHI-2024-048 ONLY (single batch, single RM lot)
├── Reasoning:
│   ├── Metal detector at 1.5mm on incoming → 2.0mm in-process
│   ├── Fragment 3mm > both thresholds → escaped detection
│   ├── Other batches used different chili lots (SP-2024-089, 095)
│   └── No other complaints on other batches
├── Affected Qty: 2,000kg produced
│   ├── Shipped: 1,850kg (92.5%)
│   ├── In FG Warehouse: 150kg (7.5%)
│   └── QI Samples: 5kg
├── Regions: North India, Wholesale Club, Online, UAE Export
└── DocStatus: Submitted (Recall Committee Chair approval)
```

### 5. Recall Execution (2024-10-15 15:30 → 2024-10-18)
```
Actions Auto-Generated from Recall Scope:
├── 1. SHIPMENT HALT: All open DN/SO for BATCH-CHI-2024-048 → STATUS: ON HOLD
├── 2. WAREHOUSE QUARANTINE: 150kg FG → Quarantine Warehouse (Stock Entry)
├── 3. DISTRIBUTOR NOTIFICATIONS (Email + Portal):
│   ├── FreshMart North: 5 stores + DC → Recall Notice RN-2024-048-FMN
│   ├── Wholesale Club: 12 stores → RN-2024-048-WSC
│   ├── Online: 247 orders → RN-2024-048-ONL (consumer emails auto)
│   └── Export: UAE consolidator → RN-2024-048-EXP (customs hold)
├── 4. CONSUMER NOTICES: Website banner, social media, press release
├── 5. REGULATORY NOTIFICATION: FSSAI (24hr), FDA (if export) - Auto-form
├── 6. REVERSE LOGISTICS: Return Authorization RA-2024-048-XXX per location
├── 7. CREDIT NOTES: Auto-generate CN for returned qty per SI
├── 8. REPLACEMENT ORDERS: SO for fresh batch (BATCH-CHI-2024-060) at no charge
└── 9. DAILY EFFECTIVENESS TRACKING: Dashboard % returned vs shipped
```

### 6. Root Cause & Corrective Action
```
NC-2024-RECALL-001 (Linked to CC-2024-1015-001)
├── Root Cause (5-Why):
│   1. Why 3mm fragment? → Metal detector threshold 2.0mm Fe
│   2. Why 2.0mm? → Set per 2022 validation (product size 50g)
│   3. Why not lower? → False rejects >5% at 1.5mm (seasoning interference)
│   4. Why interference? → Chili powder conductive, mineral content varies
│   5. Why not multi-frequency? → Single-frequency detector (2018 model)
├── Corrective Action: QA-CA-RECALL-001
│   ├── Immediate: Lower threshold to 1.5mm + manual recheck held stock
│   ├── Short-term: Validate multi-frequency detector (rental 30 days)
│   ├── Long-term: CAPEX approval for multi-frequency system (₹45L)
│   └── Supplier: SpiceCo add inline magnet + 1.0mm screen (agreed)
├── Preventive Action: QA-PA-RECALL-001
│   ├── Metal detector validation protocol updated (product-specific)
│   ├── Annual challenge test with 1.0/1.5/2.0mm Fe/Non-Fe/SS
│   ├── Supplier mineral content spec added to Chili Powder RM spec
│   └── Consumer complaint trending dashboard (metal fragment KPI)
└── DocStatus: Submitted
```

### 7. Effectiveness Verification (30/60/90 Days)
```
Recall Effectiveness Review: QMR-RECALL-2024-001
├── 30-Day (2024-11-14):
│   ├── Shipped: 1,850kg
│   ├── Returned: 1,620kg (87.6%)
│   ├── Destroyed: 1,580kg (certificates collected)
│   ├── Replaced: 1,600kg fresh batch shipped
│   ├── Consumer contacts: 12 (all refunded, no injuries)
│   ├── Regulatory: FSSAI acknowledged, no enforcement
│   └── Status: ON TARGET (>85% at 30 days)
├── 60-Day (2024-12-14):
│   ├── Returned: 1,740kg (94.1%)
│   ├── Effectiveness: EXCEEDS TARGET (>90%)
│   ├── Root cause fixes: Multi-frequency detector installed, validated
│   └── SpiceCo: Magnet + screen installed, COA updated
├── 90-Day (2025-01-13):
│   ├── Returned: 1,780kg (96.2%) - FINAL
│   ├── Zero repeat incidents
│   ├── New detector: False reject <1%, detection 1.0mm Fe
│   └── Recall CLOSED - Effectiveness: HIGHLY EFFECTIVE
└── DocStatus: Submitted (Corporate QA Director sign-off)
```

---

## Data Requirements

### Master Data (Pre-seeded)
```yaml
# items.csv additions:
- Chilli Chips 50g (FG-CHIP-CHI-50G): Shelf life 180d, metal detector threshold 2.0mm
- Chili Powder (RM-CHI-POWDER): Spec: Metal <1.0mm, Magnet separation required

# suppliers.csv:
- SpiceCo (SUP-SPICECO): Approved, COA required, Metal spec <1.0mm

# customers.csv:
- FreshMart North/South/East (multi-site)
- Wholesale Club (12 stores)
- Online Direct (consumer orders)
- Export Consolidator (UAE)
```

### Cache Keys (08_operations.py additions)
```python
self.ctx.cache_set("qi_parameters_incoming", [
    ("Metal Detection - Fe (mm)", 0, 1.0),      # Chili powder spec
    ("Metal Detection - Non-Fe (mm)", 0, 1.5),
    ("Metal Detection - SS (mm)", 0, 2.0),
    ("Visual Foreign Matter", 0, 0),
    ("Magnet Separation Check", 1, 1),          # Boolean: 1=done
])

self.ctx.cache_set("qi_parameters_in_process", [
    ("Metal Detection - Fe (mm)", 0, 2.0),      # In-process threshold
    ("Metal Detection - Non-Fe (mm)", 0, 2.5),
    ("Metal Detection - SS (mm)", 0, 3.0),
    ("Check Frequency (kg)", 500, 500),
])

self.ctx.cache_set("qi_parameters_outgoing", [
    ("Metal Detection - Fe (mm)", 0, 2.0),
    ("Weight (g)", 48, 52),
    ("Seal Integrity", 1, 1),
    ("Packaging Defects", 0, 0),
])

self.ctx.cache_set("recall_scenario_config", {
    "trigger_batch": "BATCH-CHI-2024-048",
    "trigger_rm_lot": "SP-2024-092",
    "classification": "CLASS_I",
    "hazard_type": "PHYSICAL_METAL",
    "regulatory_notify_hours": 24,
})
```

---

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| 1 | 5+ batches with full O2C/P2P history | Query: Batch genealogy complete |
| 2 | Customer complaint creates NC | CC-2024-1015-001 → NC-2024-RECALL-001 |
| 3 | Forward trace: Batch → All customers | 4 channels, 20+ locations, 247 consumer orders |
| 4 | Backward trace: Batch → RM lot | Chili Powder SP-2024-092 identified |
| 5 | Recall scope limited to 1 batch | Other 4 batches NOT in recall |
| 6 | Auto-actions: Halt, Quarantine, Notify, Credit, Replace | All 9 action types generated |
| 7 | Regulatory notification forms | FSSAI 24hr, FDA export |
| 8 | Reverse logistics tracked | Return Authorizations per location |
| 9 | Effectiveness dashboard | Daily % returned vs shipped |
| 10 | 30/60/90 day reviews | QMR-RECALL-2024-001 with metrics |
| 11 | Root cause: detector threshold + supplier | 5-Why documented, CA/PA linked |
| 12 | Preventive: Multi-frequency detector | CAPEX, validation, supplier spec change |
| 13 | DocStatus equal distribution | All recall docs: mix of Draft/Submitted |
| 14 | Mass balance: Shipped = Returned + Destroyed + In-market | 1,850 = 1,780 + 1,580 + 70 (final) |

---

## New/Updated Seeders

| Priority | File | Status |
|----------|------|--------|
| 216 | `demostackkit/seeders/02_transactions/216_incoming_quality_inspections.py` | **Shared** - Metal detection params |
| 217 | `demostackkit/seeders/02_transactions/217_in_process_quality_inspections.py` | **Shared** - Metal detector frequency |
| 230 | `demostackkit/seeders/02_transactions/230_outgoing_quality_inspections.py` | **Shared** - Final metal check |
| 232 | `demostackkit/seeders/02_transactions/232_non_conformances.py` | **Shared** - Recall NC type, regulatory notify |
| 233 | `demostackkit/seeders/02_transactions/233_quality_actions.py` | **Shared** - Recall CA/PA, CAPEX tracking |
| 234 | `demostackkit/seeders/02_transactions/234_quality_meetings.py` | **Shared** - Recall coordination, effectiveness review |
| 235 | `demostackkit/seeders/02_transactions/235_quality_reviews.py` | **Shared** - 30/60/90 day effectiveness review |
| NEW | `industries/food_processing/seeders/02_transactions/40_recall_execution.py` | **Industry** - Recall workflow automation |

---

## Unit Tests

```python
def test_scenario_11_product_recall():
    """Verify recall: complaint → trace → scope → execute → verify."""
    # 1. 5 batches full history, all QIs PASS
    # 2. Complaint on BATCH-CHI-2024-048 → NC created
    # 3. Forward trace: 4 channels, 20+ locations, 247 consumer orders
    # 4. Backward trace: Chili Powder SP-2024-092 identified
    # 5. Scope: Single batch (other 4 excluded)
    # 6. Auto-actions: 9 types generated (halt, quarantine, notify, credit, replace)
    # 7. Regulatory forms: FSSAI 24hr, FDA export
    # 8. Reverse logistics: RA per location, credit notes per SI
    # 9. Effectiveness: 30-day >85%, 60-day >90%, 90-day >95%
    # 10. Root cause: Detector threshold + seasoning interference
    # 11. CA: Immediate threshold change, PA: Multi-frequency detector
    # 12. Supplier PA: Magnet + screen, updated COA
    # 13. Mass balance closed at 90 days
```

---

## Demo Talking Points

1. **"15 minutes to full scope"** - Complaint at 14:32, recall decision at 15:00
2. **"One click traceability"** - Forward to 247 consumers, backward to supplier lot
3. **"Precision recall"** - 1 of 5 batches, 92% shipped, NOT full product line
4. **"Automated compliance"** - FSSAI 24hr notice auto-generated from recall record
5. **"Consumer-level trace"** - Online orders → individual consumer emails
6. **"Effectiveness >95%"** - Industry benchmark 80%, we hit 96%
7. **"Root cause = capability gap"** - Not operator error, detector limitation
8. **"Supplier as partner"** - SpiceCo invests in magnet/screen, shares cost
9. **"Mock recall ready"** - Same flow, test data, quarterly drill
10. **"ERPNext = Crisis Command Center"** - Single screen: scope, actions, tracking, docs

---

## Traceability Validation Steps

### Forward Traceability (Complaint → Every Consumer Unit)
```
1. Customer Complaint: CC-2024-1015-001
   → Batch: BATCH-CHI-2024-048
   → Sales Invoices: SINV-FMN-088, SINV-WSC-045, SINV-ONL-022, SINV-EXP-011
   
2. Distributor Channel (FreshMart North):
   SINV-FMN-088 → DN-FMN-088 (500kg to DC)
   → DN-FMN-089 to 093 (100kg each to 5 stores)
   → Store POS: Batch on receipt, shelf pull confirmed
   
3. Wholesale Club Channel:
   SINV-WSC-045 → DN-WSC-045 (800kg to DC)
   → 12 store DNs (auto from customer master store list)
   → Store-level recall notices
   
4. Online Direct Channel:
   SINV-ONL-022 → DN-ONL-022 (300kg to fulfillment)
   → 247 Sales Orders → 247 Delivery Notes (consumer addresses)
   → Auto-email: "Recall notice for your order #SO-XXXX"
   → Return labels generated, prepaid
   
5. Export Channel:
   SINV-EXP-011 → DN-EXP-011 (400kg to consolidator)
   → Export Shipment EXP-2024-045 (Bill of Lading linked)
   → UAE Customs hold via regulatory notification
   → Consignee notified via trade portal

✅ FORWARD COMPLETE: Every kg accounted to endpoint
```

### Backward Traceability (Recall → Root Cause)
```
1. Start: Recall RECALL-2024-001 (Batch BATCH-CHI-2024-048)
   → Work Order: WO-CHI-048
   → Material Request Items → Purchase Receipts → Purchase Orders
   
2. RM Chili Powder:
   → PR-SPC-2024-089 (Lot SP-2024-092, 1000kg)
   → PO-SPC-2024-067
   → Supplier: SpiceCo
   → Incoming QI: QI-IN-052
       ├── Metal Detection: Fe 1.5mm (spec <1.0mm) - MARGINAL PASS
       ├── Visual: PASS
       └── Magnet Check: DONE
   → Supplier COA: Metal <1.0mm (self-certified)
   
3. Process:
   → In-Process QI: QI-IP-CHI-048 (4 checks @ 500kg)
       ├── All: Fe 1.8mm, 1.9mm, 1.7mm, 1.8mm (threshold 2.0mm)
   → Outgoing QI: QI-OUT-CHI-048
       ├── Metal Detection: Fe 1.9mm (threshold 2.0mm)
   
4. Root Cause Analysis:
   → Incoming: 1.5mm (spec 1.0mm) - supplier marginal
   → In-Process: 1.8-1.9mm (threshold 2.0mm) - product effect
   → Fragment found: 3mm Fe
   → Gap: Detector threshold 2.0mm, but product effect allows 3mm escape
   → Supplier: No inline magnet, screen >2mm

✅ BACKWARD COMPLETE: Complaint → Supplier lot → Process gap → Root cause
```

### Mass Balance Verification
```
Batch BATCH-CHI-2024-048: 2,000kg Produced
├── Shipped: 1,850kg
│   ├── FreshMart North: 500kg
│   ├── Wholesale Club: 800kg
│   ├── Online Direct: 300kg
│   └── Export: 250kg (150kg held at consolidator)
├── FG Warehouse: 150kg (Quarantined Day 1)
├── QI Samples: 5kg (In-Process 4×1kg + Outgoing 1kg)
└── Waste/Reject: 0kg (no in-process rejects)

Recall Returns (90 Days):
├── FreshMart North: 480kg returned (96%)
├── Wholesale Club: 760kg returned (95%)
├── Online Direct: 280kg returned (93%) - consumer returns
├── Export: 250kg returned (100%) - customs held
├── FG Warehouse: 150kg destroyed (100%)
└── Total Returned: 1,920kg (98.4% of shipped+warehouse)

Destruction Certificates: 1,900kg (certified by waste vendor)
In-Market (unrecovered): ~70kg (consumer consumption, <5%)

✅ MASS BALANCE: 2,000 = 1,920 returned + 1,900 destroyed + 70 in-market - 5 QI (rounding)
```

### Audit Trail Verification
```
Recall Document Chain (All timestamps auto, owners tracked):
✅ CC-2024-1015-001: Created 2024-10-15 14:32, Owner: FreshMart QM (portal)
✅ NC-2024-RECALL-001: Created 2024-10-15 14:45, Owner: QA Manager
✅ RECALL-2024-001: Created 2024-10-15 15:00, Owner: Recall Committee Chair
✅ RN-2024-048-FMN/WSC/ONL/EXP: Created 2024-10-15 15:15, Auto from recall
✅ RA-2024-048-XXX: Created per return, Owner: Logistics
✅ CN-2024-048-XXX: Credit Notes per SI, Auto from RA
✅ SO-REPLACEMENT-XXX: Replacement orders, No charge
✅ FSSAI-NOTICE-2024-048: Auto-generated, Submitted 2024-10-15 15:45
✅ QA-CA-RECALL-001: CA, Target 2024-10-25, Verified 2024-11-01
✅ QA-PA-RECALL-001: PA, Target 2025-01-31, In Progress
✅ QMR-RECALL-2024-001: 30/60/90 day reviews, Submitted each

Audit Features:
✅ All DocStatus: Mix of Draft (working) / Submitted (executed)
✅ Amendment history: Recall scope amended once (export added)
✅ Print history: Recall notices printed with timestamps
✅ Versioning: CA/PA revised per review meeting
✅ Complete chain: Complaint → NC → Recall → Actions → Reviews → Closure
```

### CAPA Traceability
```
NC-2024-RECALL-001: Metal Fragment in Chilli Chips
├── Root Cause (Validated):
│   ├── Primary: Detector threshold 2.0mm > fragment 3mm escape window
│   ├── Contributing: Chili powder conductivity → false rejects at lower threshold
│   ├── Contributing: Supplier no inline magnet, coarse screen
│   └── Systemic: Single-frequency detector, no product-specific validation
│
├── Corrective Action: QA-CA-RECALL-001
│   ├── Immediate (24hr): Threshold 1.5mm + 100% recheck held stock
│   ├── Short-term (30 days): Rental multi-frequency detector validation
│   ├── Long-term (90 days): CAPEX ₹45L for permanent multi-frequency
│   ├── Supplier (30 days): SpiceCo install magnet + 1.0mm screen
│   ├── Verification: 100% recheck PASS, rental detector validated
│   └── Status: COMPLETED (Verified QMR-RECALL-2024-001 30-day)
│
├── Preventive Action: QA-PA-RECALL-001
│   ├── 1. Detector validation protocol: Product-specific, challenge 1.0/1.5/2.0mm
│   ├── 2. Annual challenge test schedule (Calibration Master)
│   ├── 3. Chili Powder RM spec: Add mineral content range, magnet mandatory
│   ├── 4. Complaint KPI dashboard: Metal fragment trend (target 0)
│   ├── 5. Mock recall quarterly: Different product, different hazard
│   ├── Effectiveness Metrics:
│   │   ├── Detection capability: 1.0mm Fe (was 2.0mm)
│   │   ├── False reject rate: <1% (was >5% at 1.5mm single-freq)
│   │   ├── Recall readiness: Mock recall <30 min scope
│   │   └── Zero repeat incidents: 12 months
│   ├── Target: 2025-01-31
│   └── Status: IN PROGRESS (Detector installed, validating)
│
├── Recall Effectiveness Reviews:
│   ├── 30-Day: QMR-RECALL-2024-001-30D - 87.6% returned, CA verified
│   ├── 60-Day: QMR-RECALL-2024-001-60D - 94.1%, PA 50% (detector UAT)
│   ├── 90-Day: QMR-RECALL-2024-001-90D - 96.2%, PA 100%, CLOSED
│   └── Regulatory: FSSAI closure letter received
│
└── Continuous Improvement:
    ├── New detector: Multi-frequency, AI-assisted product learning
    ├── Supplier portal: SpiceCo uploads COA + metal test per lot
    ├── Consumer app: Batch traceability QR on pack (future)
    └── Industry benchmark: Share anonymized recall data with CII-FACE
```

### Financial Traceability
```
Recall Cost Analysis (BATCH-CHI-2024-048):
├── Direct Recall Costs:
│   ├── Reverse Logistics: 1,920kg × ₹12/kg = ₹23,040
│   ├── Destruction: 1,900kg × ₹8/kg = ₹15,200
│   ├── Replacement Production: 1,920kg × ₹180/kg = ₹3,45,600
│   ├── Replacement Shipping: 1,920kg × ₹15/kg = ₹28,800
│   ├── Credit Notes: ₹5,76,000 (1,920kg × ₹300/kg retail)
│   ├── Consumer Refunds: 12 × ₹500 = ₹6,000
│   ├── Regulatory/Legal: ₹50,000
│   ├── Notification/Communication: ₹25,000
│   └── Investigation/Testing: ₹75,000
├── Indirect Costs:
│   ├── Brand Impact: Estimated ₹10,00,000 (survey-based)
│   ├── Lost Sales (2 weeks): ₹15,00,000
│   ├── Distributor Goodwill: ₹2,00,000 (promo support)
│   └── Management Time: 200 hrs × ₹3,000 = ₹6,00,000
├── Total Recall Cost: ~₹44,44,640

Preventive Investment (QA-PA-RECALL-001):
├── Multi-frequency Detector: ₹45,00,000
├── Validation Studies: ₹5,00,000
├── Supplier Magnet/Screen (50% share): ₹3,00,000
├── Protocol Updates/Training: ₹2,00,000
├── Mock Recall Program: ₹1,00,000/year
└── Total PA Investment: ₹56,00,000

ROI Analysis:
├── Recall Probability Reduction: 90% (single-freq → multi-freq)
├── Expected Annual Recall Cost (without PA): ₹44L × 0.2/yr = ₹8.8L/yr
├── Expected Annual Recall Cost (with PA): ₹44L × 0.02/yr = ₹0.88L/yr
├── Annual Savings: ₹7.92L/yr
├── Payback Period: ₹56L / ₹7.92L = 7.1 years
├── NPV (10yr, 12%): Positive
└── Intangible: Brand protection, regulatory confidence, export access

Cost of Quality Breakdown:
├── Prevention: ₹56L (PA) + ₹10L/yr (ongoing) = ~₹15L/yr avg
├── Appraisal: Metal detection ₹25L/yr (current)
├── Internal Failure: Rework/Scrap ₹5L/yr
├── External Failure: This recall ₹44L (one-time)
└── Total CoQ Year 1: ~₹90L (recall spikes external failure)

→ Tracked via: Project accounting (PA), Cost Centers (Recall), Expense Claims, Customer P&L
```