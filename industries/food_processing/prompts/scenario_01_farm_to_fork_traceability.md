# Scenario 1: Complete Farm-to-Fork Traceability

## Business Story
> "Show me how a mango juice batch flows from farmer procurement through production to customer delivery, with full traceability at every step."

---

## Demo Objective
Demonstrate **end-to-end batch traceability** across Procurement → Production → Quality → Sales for a food manufacturing batch.

---

## Seeders Required (Execution Order)

| Priority | Seeder File | Type | Purpose |
|----------|-------------|------|---------|
| 10-30 | Master: Items, Suppliers, Customers, Warehouses | Master | Create RM (Mango Pulp), FG (Mango Juice 1L), Farmers, Distributors |
| 40-70 | Master: Operations, Routing, BOM | Master | BOM: 1.2kg pulp → 1L juice; Routing with QC operation |
| 201-205 | Purchase: MR → RFQ → SQ → PO | Transaction | PO for 5000kg mango pulp from Farmer Coop |
| 211 | Purchase Receipt | Transaction | GRN for 4800kg (2% shortage), batch **MNG-2024-001** |
| **216** | **Incoming QC (Shared)** | **Transaction** | **QI on mango pulp: Brix 13.5, pH 3.8, Temp 4°C → ACCEPTED** |
| 215 | Production (Work Order) | Transaction | WO for 4000L Mango Juice using batch MNG-2024-001 |
| 215 | Production (Job Cards + In-Process QI) | Transaction | JC for Pulping, Cooking, Filling - each with **In-Process QI** |
| **230** | **Outgoing QC (Shared)** | **Transaction** | **QI on Juice batch: Brix 14.2, pH 3.6, Weight 1002g, Seal OK → ACCEPTED** |
| 220 | Delivery Note | Transaction | DN for 3500L to Distributor with batch traceability |
| 221 | Sales Invoice | Transaction | SI against DN |
| 223 | Payment Entry | Transaction | Payment received |

---

## Demo Script (Click Path)

### 1. Batch Traceability Dashboard
```
Open Batch: MNG-2024-001
└── Shows complete chain:
    ├── Supplier: Farmer Coop (PO: PO-2024-001)
    ├── Purchase Receipt: PR-2024-001 (4800kg)
    ├── Incoming QI: QI-IN-2024-001 (ACCEPTED - Brix 13.5, pH 3.8, 4°C)
    ├── Work Order: WO-2024-001 (4000L Mango Juice)
    ├── Job Cards:
    │   ├── JC-PULPING (In-Process QI: QI-IP-2024-001)
    │   ├── JC-COOKING (In-Process QI: QI-IP-2024-002)
    │   └── JC-FILLING (In-Process QI: QI-IP-2024-003)
    ├── Outgoing QI: QI-OUT-2024-001 (ACCEPTED - Brix 14.2, pH 3.6, 1002g, Seal OK)
    ├── Delivery Note: DN-2024-001 (3500L to Distributor)
    └── Sales Invoice: SI-2024-001
```

### 2. Stock Ledger Report
```
Report → Stock → Stock Ledger
Filter: Item = "Mango Juice 1L", Batch = "MNG-2024-001"
Result: Shows every movement with warehouse, qty, voucher reference
```

### 3. Quality Inspection Timeline
```
List → Quality Inspection
Filter: Batch = "MNG-2024-001"
Result: 5 inspections (1 Incoming + 3 In-Process + 1 Outgoing)
Each shows: readings, status, inspector, date
```

---

## Data Requirements

### Master Data (Pre-seeded)
```yaml
# items.csv must include:
- Mango Pulp (RM): batch_tracking=1, has_batch_no=1, batch_series=MNG-.YYYY.-
- Mango Juice 1L (FG): batch_tracking=1, has_batch_no=1, batch_series=MNG-JUICE-.YYYY.-
- Spice Blend (RM): for seasoning variant
- Packaging Materials (RM): Bottles 1L, Caps, Labels, Cartons

# suppliers.csv:
- Farmer Coop (Mango Pulp supplier)
- Packaging Supplier

# customers.csv:
- Regional Distributor
- Retail Chain
```

### Industry Configuration (industry.yaml)
```yaml
seed:
  volumes:
    incoming_quality_inspections: 25   # For this scenario + others
    in_process_quality_inspections: 20  # From Production seeder
    outgoing_quality_inspections: 25    # For this scenario + others
  opening_stock:
    enabled: true
    warehouse: "Raw Material Store"
    fg_warehouse: "Finished Goods Store"
```

### Cache Keys Required (set by master seeders)
```python
# In 08_operations.py:
self.ctx.cache_set("qc_operation_name", "Metal Detection & Final QC")
self.ctx.cache_set("qc_inspection_parameters", [
    ("Brix (°Bx)", 11, 16),
    ("pH", 3.2, 4.5),
    ("Net Weight (g)", 95, 105),
    ("Moisture (%)", 1, 5),
    ("Seal Integrity (0/1)", 1, 1),
])

# For Incoming QC (NEW - add to 08_operations.py or 03_items.py):
self.ctx.cache_set("qi_parameters_incoming", [
    ("Temperature (°C)", 0, 5),
    ("Brix (°Bx)", 8, 15),
    ("pH", 3.0, 4.0),
    ("Microbial Count (CFU/g)", 0, 1000),
    ("Foreign Material (0/1)", 0, 0),
])

# For Outgoing QC (NEW):
self.ctx.cache_set("qi_parameters_outgoing", [
    ("Brix (°Bx)", 11, 16),
    ("pH", 3.2, 4.5),
    ("Net Weight (g)", 95, 105),
    ("Moisture (%)", 1, 5),
    ("Seal Integrity (0/1)", 1, 1),
])
```

---

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| 1 | Batch MNG-2024-001 traceable end-to-end | Open batch → shows all 10 linked documents |
| 2 | All 3 QI types present with readings | QI list filtered by batch shows 5 records |
| 3 | Incoming QI at priority 216 (shared seeder) | `grep priority demostackkit/seeders/02_transactions/216_incoming_quality_inspections.py` |
| 4 | In-Process QI from Production seeder (215) | Job Cards show linked QI in Production seeder |
| 5 | Outgoing QI at priority 230 (shared seeder) | `grep priority demostackkit/seeders/02_transactions/230_outgoing_quality_inspections.py` |
| 6 | Stock Ledger shows batch movements | Run report, verify qty in/out matches DN |
| 7 | Delivery Note references batch | DN print format shows batch no. |
| 8 | Sales Invoice links to DN | SI → Items → DN reference populated |

---

## New Seeders to Create

| Priority | File | Status |
|----------|------|--------|
| 216 | `demostackkit/seeders/02_transactions/216_incoming_quality_inspections.py` | **NEW - Shared** |
| 230 | `demostackkit/seeders/02_transactions/230_outgoing_quality_inspections.py` | **NEW - Shared** |

## Existing Seeders to Update

| Priority | File | Change |
|----------|------|--------|
| 215 | `demostackkit/seeders/02_transactions/215_production.py` | Ensure In-Process QI created for each Job Card with QC operation |

---

## Industry Migration

For food_processing:
1. Disable `seeders/02_transactions/03_quality_inspections.py` (move to `.disabled`)
2. Add volumes to `industry.yaml`
3. Add cache keys in `08_operations.py`
4. Run shared seeders 216, 230

---

## Unit Tests

```python
def test_scenario_1_farm_to_fork_traceability():
    """Verify complete batch traceability chain exists."""
    # 1. Batch MNG-2024-001 exists
    # 2. Purchase Receipt with batch MNG-2024-001
    # 3. Incoming QI (priority 216) linked to PR + batch
    # 4. Work Order using batch MNG-2024-001
    # 5. Job Cards with In-Process QI
    # 6. Outgoing QI (priority 230) linked to batch
    # 7. Delivery Note with batch
    # 8. Sales Invoice linked to DN
```

---

## Traceability Validation Steps

### Forward Traceability (RM → Customer)
```
1. Open Raw Material Batch: MNG-2024-001 (Mango Pulp)
   → Stock Ledger: Shows PR-2024-001 (Receipt 4800kg)
   → Incoming QI: QI-IN-2024-001 (ACCEPTED)
   → Work Order: WO-2024-001 (Consumed 4000kg → Produced Mango Juice)
   
2. Open FG Batch: MNG-JUICE-2024-001 (Mango Juice 1L)
   → Stock Ledger: Shows WO-2024-001 (Production 4000L)
   → Job Cards: JC-PULPING, JC-COOKING, JC-FILLING (with In-Process QIs)
   → Outgoing QI: QI-OUT-2024-001 (ACCEPTED)
   → Delivery Note: DN-2024-001 (Shipped 3500L)
   → Sales Invoice: SI-2024-001
   → Customer: Regional Distributor

3. Verify Batch Genealogy Report:
   → Reports → Stock → Batch Genealogy
   → Input: FG Batch MNG-JUICE-2024-001
   → Output: Tree showing RM Batch MNG-2024-001 → FG Batch
```

### Backward Traceability (Customer → RM)
```
1. Start from Customer Complaint: "Off-flavor in Mango Juice batch MNG-JUICE-2024-001"
   → Sales Invoice: SI-2024-001
   → Delivery Note: DN-2024-001
   → Outgoing QI: QI-OUT-2024-001 (All params PASS)
   → Work Order: WO-2024-001
   → Job Cards: In-Process QIs (All PASS)
   → Raw Material Consumption: Mango Pulp batch MNG-2024-001 (4000kg)
   → Purchase Receipt: PR-2024-001
   → Incoming QI: QI-IN-2024-001 (Brix 13.5, pH 3.8 - PASS)
   → Supplier: Farmer Coop
   → Root Cause: Check Farmer Coop harvest date, storage, transport
```

### Mass Balance Verification
```
RM Received: 4800kg (PR-2024-001)
RM Consumed: 4000kg (WO-2024-001)
RM Remaining: 800kg (Stock Ledger)
FG Produced: 4000L (WO-2024-001)
FG Shipped: 3500L (DN-2024-001)
FG In Stock: 500L (Stock Ledger)
Yield: 4000L / 4000kg = 1.0 L/kg (Expected: 1.0 L/kg per BOM)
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
```

---

## Demo Talking Points

1. **"One-click traceability"** - Click batch, see entire history
2. **"Three quality gates"** - Incoming, In-Process (3x), Outgoing
3. **"Real specifications"** - Brix, pH, Weight, Seal - food industry params
4. **"Batch genealogy"** - Raw material batch → FG batch linkage
5. **"Audit ready"** - Every document linked, tamper-evident chain
6. **"Mass balance closes"** - 4800kg in → 4000kg consumed → 4000L out → 3500L shipped
7. **"Forward & backward"** - Trace from farm to fork AND fork to farm
8. **"Genealogy report"** - Visual tree for auditors