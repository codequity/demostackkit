# Master Implementation Prompt: Food Processing Industry - 12 Real-World Scenarios (+ 1 Planned)

> **Purpose**: Single prompt to feed to agent for implementing 100% real demo data with all possible use cases for food_processing industry. Tracks what is implemented vs not implemented across all 12+ scenarios.

---

## 📋 Scenario Implementation Tracker

| # | Scenario | Status | Key Seeders Needed | Traceability Added |
|---|----------|--------|-------------------|-------------------|
| 1 | Farm-to-Fork Traceability | ⏳ NOT STARTED | 216, 217, 230, 232-235 | ✅ Complete |
| 2 | Supplier Quality Failure | ⏳ NOT STARTED | 216, 230, 232-235 | ✅ Complete |
| 3 | In-Process Deviation | ⏳ NOT STARTED | 217, 230, 232-235 | ✅ Complete |
| 4 | Customer Complaint | ⏳ NOT STARTED | 230, 232-235 | ✅ Complete |
| 5 | Cold Chain Excursion | ⏳ NOT STARTED | 216, 230, 232-235 | ✅ Complete |
| 6 | New Product Launch | ⏳ NOT STARTED | All (master + txn) | ✅ Complete |
| 7 | Internal Audit | ⏳ NOT STARTED | 231, 235 | ✅ Complete |
| 8 | Supplier Audit | ⏳ NOT STARTED | 216, 231, 235 | ✅ Complete |
| 9 | Shelf-Life Expiry | ⏳ NOT STARTED | 230, 235 | ✅ Complete |
| 10 | Multi-Site QMS | ⏳ NOT STARTED | 217, 230, 232-235 | ✅ Complete |
| 11 | **Product Recall** | ⏳ NOT STARTED | 216, 217, 230, 232-235, 235 | ✅ Complete |
| 12 | **Allergen Management** | ⏳ NOT STARTED | 216, 217, 230, 232-235, 41, 42 | ✅ Complete |
| 13 | **Recipe/Formulation Management** | 📋 PLANNED | 216, 217, 230, 232-235, new | 📋 PLANNED |

**Legend**: ✅ = Done | 🔄 IN PROGRESS | ⏳ NOT STARTED | ❌ BLOCKED | 📋 PLANNED

---

## 🎯 Master Agent Instructions

You are implementing the **food_processing industry** for DemoStackKit to achieve **100% real demo data with all possible use cases**. 

### Your Task

Implement all 10 scenarios below. For each scenario:
1. **Check existing seeders** in `industries/food_processing/seeders/` and `demostackkit/seeders/`
2. **Create missing seeders** following the seeder architecture patterns
3. **Run seeders** in priority order to populate demo data
4. **Verify traceability** using the validation steps in each scenario
5. **Update this tracker** with implementation status

### Critical Rules (from CLAUDE.md & Seeder Patterns)

1. **Script generation, not API calls** - Build Python script strings with JSON-embedded data, run via `docker exec` in ERPNext backend
2. **Deterministic randomness** - Use `self.ctx.random` (seeded `random.Random`), never global `random`
3. **Equal status distribution** - 25% each across ALL valid ERPNext DocStatus values per DocType
4. **f-string escaping** - Use `{{` and `}}` for literal braces in generated scripts; pass dicts via `json.dumps()`
5. **Status weights via payload** - Never reference host globals (`_TASK_STATUS_WEIGHTS`, etc.) in generated scripts
6. **Cache handoffs** - Use `self.ctx.cache_set()` / `cache_get()` with stdout markers like `DSK_PURCHASE_INVOICES::`
6. **Priority ordering** - Seeders run by priority (see each scenario's seeder matrix)

---

## 📁 Scenario Files Reference

All scenario prompts are in `/Users/ashok/src/demostackkit/industries/food_processing/prompts/`:

| File | Scenario |
|------|----------|
| `scenario_01_farm_to_fork_traceability.md` | 1. Farm-to-Fork |
| `scenario_02_supplier_quality_failure.md` | 2. Supplier Quality Failure |
| `scenario_03_in_process_deviation.md` | 3. In-Process Deviation |
| `scenario_04_customer_complaint.md` | 4. Customer Complaint |
| `scenario_05_cold_chain_excursion.md` | 5. Cold Chain Excursion |
| `scenario_06_new_product_launch.md` | 6. New Product Launch |
| `scenario_07_internal_audit.md` | 7. Internal Audit |
| `scenario_08_supplier_audit.md` | 8. Supplier Audit |
| `scenario_09_shelf_life_expiry.md` | 9. Shelf-Life Expiry |
| `scenario_10_multi_site_qms.md` | 10. Multi-Site QMS |
| `scenario_11_product_recall.md` | 11. Product Recall |
| `scenario_12_allergen_management.md` | 12. Allergen Management |
| `scenario_13_recipe_formulation_management.md` | 13. Recipe/Formulation (PLANNED) |

Each scenario file contains:
- Business story & demo objective
- Seeder matrix (priority, file, type, purpose)
- Demo script (click path with data)
- Data requirements & cache keys
- Acceptance criteria table
- New/updated seeders needed
- Unit test template
- Demo talking points
- **Traceability validation steps** (Forward, Backward, Mass Balance, Audit Trail, CAPA, Financial)

---

## 🔧 Shared Seeders Required (Cross-Scenario)

These **shared seeders** (in `demostackkit/seeders/02_transactions/`) must be created first as they're used by multiple scenarios:

| Priority | Seeder | Purpose | Scenarios Using |
|----------|--------|---------|-----------------|
| 216 | `216_incoming_quality_inspections.py` | Incoming QC on Purchase Receipts (RM/PM) | 1, 2, 5, 8, 10 |
| 217 | `217_in_process_quality_inspections.py` | In-Process QC on Work Orders | 1, 3, 10 |
| 230 | `230_outgoing_quality_inspections.py` | Outgoing QC on Delivery Notes/Stock Entries | 1-10 (ALL) |
| 231 | `231_quality_reviews.py` | Quality Review (Internal Audit, Mgmt Review) | 7, 10 |
| 232 | `232_non_conformances.py` | Non Conformance (process, product, supplier) | 1-5, 7-10 |
| 233 | `233_quality_actions.py` | Quality Actions (CA/PA) | 1-5, 7-10 |
| 234 | `234_quality_meetings.py` | Quality Meetings (HACCP, Mgmt Review) | 7, 10 |
| 235 | `235_quality_feedback.py` | Customer Feedback (complaints, compliments) | 4, 10 |

**Note**: Food processing currently has industry-specific QMS seeders at priorities 10-14. These need to be **migrated to shared layer** at 231-235 with industry-agnostic logic + industry-specific parameter configs via cache.

---

## 🌱 Industry-Specific Seeders (Current State)

### Master Data Seeders (`industries/food_processing/seeders/01_master/`)
| Priority | File | Status |
|----------|------|--------|
| 100 | `01_company_master.py` | ✅ Exists |
| 101 | `02_item_master.py` | ✅ Exists |
| 102 | `03_warehouse_master.py` | ✅ Exists |
| 103 | `04_bom_master.py` | ✅ Exists |
| 104 | `05_routing_master.py` | ✅ Exists |
| 105 | `06_customer_master.py` | ✅ Exists |
| 106 | `07_supplier_master.py` | ✅ Exists |
| 107 | `08_operations.py` | ✅ Exists (needs QC param cache keys) |
| 108 | `09_haccp_master.py` | ✅ Exists |
| 109 | `10_quality_procedure.py` | ✅ Exists |
| 110 | `11_employees.py` | ✅ Exists |

### Transaction Seeders (`industries/food_processing/seeders/02_transactions/`)
| Priority | File | Status |
|----------|------|--------|
| 200 | `20_material_requests.py` | ✅ Exists |
| 205 | `21_purchase_orders.py` | ✅ Exists |
| 210 | `22_purchase_receipts.py` | ✅ Exists |
| 211 | `23_purchase_invoices.py` | ✅ Exists |
| 215 | `24_work_orders.py` | ✅ Exists |
| 220 | `25_stock_entries.py` | ✅ Exists |
| 221 | `26_sales_invoices.py` | ✅ Exists |
| 222 | `27_delivery_notes.py` | ✅ Exists |
| 223 | `28_payment_entries.py` | ✅ Exists |
| 224 | `29_sales_orders.py` | ✅ Exists |
| 225 | `30_quotations.py` | ✅ Exists |
| 226 | `31_purchase_returns.py` | ✅ Exists |
| 227 | `32_sales_returns.py` | ✅ Exists |
| 228 | `33_landed_cost_vouchers.py` | ✅ Exists |
| **10-14** | **QMS (industry-specific)** | ⚠️ **Migrate to shared 231-235** |

---

## 📦 Implementation Phases

### Phase 0: Setup & Validation (Run First)
```bash
# 1. Validate current state
cd /Users/ashok/src/demostackkit
make test-unit
make lint

# 2. Check existing seeders
ls -la industries/food_processing/seeders/01_master/
ls -la industries/food_processing/seeders/02_transactions/
ls -la demostackkit/seeders/02_transactions/

# 3. Review industry.yaml for volume config
cat industries/food_processing/industry.yaml
```

### Phase 1: Create Shared QMS Seeders (Priorities 216, 217, 230-235)
**Target**: `demostackkit/seeders/02_transactions/`

For each seeder:
1. Follow pattern from `215_incoming_qc.py` (incoming), `217_in_process_qc.py` pattern
2. Use `self.ctx.random` for deterministic randomness
3. Implement equal status distribution across ALL valid DocStatus values
4. Accept parameters via JSON payload (status_weights, qi_parameters from cache)
5. Output cache markers for downstream seeders
6. Write unit test in `tests/unit/test_<seeder_name>.py`

**Required cache keys from industry seeders** (to be added in `08_operations.py`):
```python
# Incoming QC params (for RM/PM)
self.ctx.cache_set("qi_parameters_incoming", [...])

# In-Process QC params (for Work Orders)
self.ctx.cache_set("qi_parameters_in_process", [...])

# Outgoing QC params (for FG)
self.ctx.cache_set("qi_parameters_outgoing", [...])
```

### Phase 2: Migrate Industry QMS to Shared Layer
Move food_processing QMS seeders (priorities 10-14) → shared (231-235):
- 10_quality_review.py → 231 (shared, add review_type param)
- 11_non_conformance.py → 232 (shared, add nc_type param)
- 12_corrective_action.py → 233 (shared, add action_type param)
- 13_preventive_action.py → 233 (merged with CA)
- 14_quality_meeting.py → 234 (shared)
- Add 235_quality_feedback.py (shared, new)

### Phase 3: Update Industry Master Data for Scenarios
Enhance `08_operations.py`, `09_haccp_master.py`, `10_quality_procedure.py`, `11_employees.py` with:
- Scenario-specific QC parameters (incoming, in-process, outgoing)
- HACCP plans per scenario
- Quality procedures per scenario
- Employee roles per scenario

### Phase 4: Implement Each Scenario (1-13)

For each scenario:
1. **Read scenario prompt** from prompts/ folder
2. **Identify missing seeders** (shared + industry-specific)
3. **Create/extend seeders** as needed
4. **Run seeders in priority order**:
   ```bash
   # Master data first
   demostackkit seed food_processing --phase master
   
   # Then transactions (or specific priorities)
   demostackkit seed food_processing --phase transactions
   ```
5. **Verify with traceability steps** from scenario prompt
6. **Update tracker** in this document (✅/🔄/⏳)

**Note**: Scenarios 11-13 are bonus client-demo scenarios (Product Recall, Allergen Management, Recipe/Formulation Management) - prioritize 1-10 first, then 11-13 for client demos.

### Phase 5: Validation & Testing
```bash
# Run all unit tests
make test-unit

# Lint
make lint

# Full seed run (deterministic reset)
demostackkit reset food_processing --confirm
demostackkit seed food_processing --phase all
```

---

## ✅ Implementation Checklist per Scenario

### Scenario 1: Farm-to-Fork Traceability
- [ ] Shared: 216_incoming_quality_inspections.py
- [ ] Shared: 217_in_process_quality_inspections.py
- [ ] Shared: 230_outgoing_quality_inspections.py
- [ ] Shared: 232_non_conformances.py
- [ ] Shared: 233_quality_actions.py
- [ ] Shared: 235_quality_reviews.py
- [ ] Industry: Enhanced 08_operations.py with all QC params
- [ ] Industry: 09_haccp_master.py with CCP monitoring
- [ ] Run & verify forward/backward traceability
- [ ] Verify mass balance (farm → fork)
- [ ] Verify CAPA traceability
- [ ] **Status**: ⏳ NOT STARTED

### Scenario 2: Supplier Quality Failure
- [ ] Shared: 216_incoming_quality_inspections.py (incoming QC fail)
- [ ] Shared: 230_outgoing_quality_inspections.py
- [ ] Shared: 232_non_conformances.py (supplier NC)
- [ ] Shared: 233_quality_actions.py (CA: rework/return, PA: supplier dev)
- [ ] Shared: 235_quality_reviews.py (supplier performance)
- [ ] Industry: Supplier master with quality ratings
- [ ] Run & verify traceability (RM → FG → Customer)
- [ ] **Status**: ⏳ NOT STARTED

### Scenario 3: In-Process Deviation
- [ ] Shared: 217_in_process_quality_inspections.py (deviation detection)
- [ ] Shared: 230_outgoing_quality_inspections.py
- [ ] Shared: 232_non_conformances.py (process deviation)
- [ ] Shared: 233_quality_actions.py (CA: rework, PA: process control)
- [ ] Industry: Work orders with CCP monitoring
- [ ] Run & verify NC-CAPA-verification flow
- [ ] **Status**: ⏳ NOT STARTED

### Scenario 4: Customer Complaint
- [ ] Shared: 230_outgoing_quality_inspections.py
- [ ] Shared: 232_non_conformances.py (customer complaint NC)
- [ ] Shared: 233_quality_actions.py (CA: recall/containment, PA: process fix)
- [ ] Shared: 235_quality_feedback.py (customer feedback)
- [ ] Industry: Sales flow with batch traceability
- [ ] Run & verify forward/backward traceability + CAPA
- [ ] **Status**: ⏳ NOT STARTED

### Scenario 5: Cold Chain Excursion
- [ ] Shared: 216_incoming_quality_inspections.py (receiving temp check)
- [ ] Shared: 230_outgoing_quality_inspections.py (dispatch temp check)
- [ ] Shared: 232_non_conformances.py (temp excursion NC)
- [ ] Shared: 233_quality_actions.py (CA: disposition, PA: monitoring)
- [ ] Industry: Cold chain items, warehouse temp logs
- [ ] Run & verify mass balance + financial impact
- [ ] **Status**: ⏳ NOT STARTED

### Scenario 6: New Product Launch
- [ ] All master seeders (items, BOMs, routings, HACCP)
- [ ] All transaction seeders (trials → commercial)
- [ ] Shared: 216, 217, 230 (trial QC)
- [ ] Shared: 231, 232, 233 (trial reviews, deviations, actions)
- [ ] Industry: R&D items, trial WOs, commercial launch
- [ ] Run & verify full NPD lifecycle traceability
- [ ] **Status**: ⏳ NOT STARTED

### Scenario 7: Internal Audit
- [ ] Shared: 231_quality_reviews.py (audit review type)
- [ ] Shared: 232_non_conformances.py (audit findings)
- [ ] Shared: 233_quality_actions.py (audit CA/PA)
- [ ] Shared: 234_quality_meetings.py (closing meeting)
- [ ] Industry: Audit schedule, checklists, auditors
- [ ] Run & verify audit trail + CAPA closure
- [ ] **Status**: ⏳ NOT STARTED

### Scenario 8: Supplier Audit
- [ ] Shared: 216_incoming_quality_inspections.py
- [ ] Shared: 231_quality_reviews.py (supplier audit review)
- [ ] Shared: 232_non_conformances.py (supplier audit findings)
- [ ] Shared: 233_quality_actions.py (supplier CA/PA)
- [ ] Shared: 234_quality_meetings.py (supplier meeting)
- [ ] Industry: Supplier audit schedule, questionnaires
- [ ] Run & verify supplier quality trend
- [ ] **Status**: ⏳ NOT STARTED

### Scenario 9: Shelf-Life Expiry
- [ ] Shared: 230_outgoing_quality_inspections.py (shelf-life params)
- [ ] Shared: 235_quality_reviews.py (shelf-life study review)
- [ ] Industry: Shelf-life study protocol, accelerated/real-time
- [ ] Industry: Expiry tracking, FEFO alerts
- [ ] Run & verify study → commercial expiry traceability
- [ ] **Status**: ⏳ NOT STARTED

### Scenario 10: Multi-Site QMS
- [ ] Shared: 217_in_process_quality_inspections.py (central spec)
- [ ] Shared: 230_outgoing_quality_inspections.py (central spec)
- [ ] Shared: 232_non_conformances.py (multi-site NC)
- [ ] Shared: 233_quality_actions.py (site CA, corporate PA)
- [ ] Shared: 235_quality_reviews.py (corporate QA review)
- [ ] Industry: Multi-company setup, central params, site BOMs
- [ ] Run & verify harmonized release
- [ ] **Status**: ⏳ NOT STARTED

### Scenario 11: Product Recall (Bonus - Client Demo)
- [ ] Shared: 216_incoming_quality_inspections.py
- [ ] Shared: 217_in_process_quality_inspections.py
- [ ] Shared: 230_outgoing_quality_inspections.py
- [ ] Shared: 232_non_conformances.py (recall trigger)
- [ ] Shared: 233_quality_actions.py (recall CA: notification, retrieval, disposal)
- [ ] Shared: 235_quality_reviews.py (recall effectiveness review)
- [ ] Industry: Recall management workflow, batch traceability
- [ ] Run & verify full recall traceability (mock recall + actual)
- [ ] **Status**: ⏳ NOT STARTED

### Scenario 12: Allergen Management (Bonus - Client Demo)
- [ ] Shared: 216_incoming_quality_inspections.py (allergen ELISA)
- [ ] Shared: 217_in_process_quality_inspections.py (changeover validation)
- [ ] Shared: 230_outgoing_quality_inspections.py (label verification)
- [ ] Shared: 232_non_conformances.py (label mismatch NC)
- [ ] Shared: 233_quality_actions.py (label recall CA, print-validation PA)
- [ ] Shared: 235_quality_reviews.py (allergen management review)
- [ ] Industry: 12_allergen_master.py, 41_changeover_validation.py, 42_label_verification.py
- [ ] Run & verify allergen matrix + changeover + label + consumer portal
- [ ] **Status**: ⏳ NOT STARTED

### Scenario 13: Recipe/Formulation Management (Bonus - Client Demo) 📋 PLANNED
- [ ] Shared: 216, 217, 230 (formulation QC)
- [ ] Shared: 232, 233 (formulation deviation NC/CAPA)
- [ ] Industry: Formulation master, version control, yield management, cost rollup
- [ ] Run & verify formulation → BOM → production → cost traceability
- [ ] **Status**: 📋 PLANNED

---

## 🔍 Traceability Validation Framework (All Scenarios)

Each scenario has **6 validation sections** - verify ALL before marking scenario complete:

### 1. Forward Traceability
```
Source → Process → Intermediate → Final Product → Customer
✓ Every step linked via batch/lot numbers
✓ QC results at each step accessible
✓ Specifications referenced at each step
```

### 2. Backward Traceability
```
Customer Complaint/Feedback → Final Product → Process → Raw Material
✓ Single-click trace from complaint to root cause
✓ All intermediate QIs accessible
✓ Supplier info traceable to RM batch
```

### 3. Mass Balance Verification
```
Input Qty = Output Qty + Waste + Samples + Loss
✓ Every kg accounted for
✓ QI sample quantities tracked
✓ Rework/yield calculations correct
```

### 4. Audit Trail Verification
```
✓ Creation/modified timestamps on all docs
✓ Owner/user on all docs
✓ DocStatus chain (Draft/Submitted/Cancelled)
✓ Amendment/version history
✓ Print/access logs
✓ Complete document chain unbroken
```

### 5. CAPA Traceability
```
NC → Root Cause (5-Why) → CA (containment + fix) → PA (systemic) → Verification → Effectiveness
✓ NC linked to source QI/event
✓ Root cause documented & verified
✓ CA implemented & verified
✓ PA implemented & effectiveness measured
✓ Review meeting closes loop
```

### 6. Financial Traceability
```
Cost of Quality = Prevention + Appraisal + Internal Failure + External Failure
✓ All QC costs tracked (Prevention + Appraisal)
✓ Rework/scrap/recall costs (Internal Failure)
✓ Complaint/return/warranty costs (External Failure)
✓ ROI on preventive actions calculated
```

---

## 📊 Progress Tracking (Update as You Go)

### Overall Progress
```
Scenarios Complete: 0/13 (10 core + 3 bonus)
Shared Seeders Created: 0/8
Industry Seeders Updated: 0/14 (+3 new for allergen + 1 planned for recipe)
Unit Tests Passing: 0/0
Lint Clean: ❌
```

### Per-Scenario Detailed Status

| Scenario | Master Data | Shared Txn Seeders | Industry Txn Seeders | Traceability Verified | Unit Tests | Overall |
|----------|-------------|-------------------|---------------------|----------------------|------------|---------|
| 1 Farm-to-Fork | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| 2 Supplier Quality | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| 3 In-Process Deviation | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| 4 Customer Complaint | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| 5 Cold Chain | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| 6 New Product Launch | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| 7 Internal Audit | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| 8 Supplier Audit | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| 9 Shelf-Life | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| 10 Multi-Site QMS | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ | ⏳ |
| 11 Product Recall | ⏳ | ⏳ | ⏳ | ✅ | ⏳ | ⏳ |
| 12 Allergen Management | ⏳ | ⏳ | ⏳ | ✅ | ⏳ | ⏳ |
| 13 Recipe/Formulation | 📋 | 📋 | 📋 | 📋 | 📋 | 📋 |

---

## 🚀 Quick Start Commands

```bash
# 1. Activate venv
source ~/src/demostackkit/venv/bin/activate

# 2. Run validation
cd /Users/ashok/src/demostackkit
make test-unit
make lint

# 3. Check current seeder state
python -c "
from demostackkit.seeder.loader import SeederLoader
loader = SeederLoader('food_processing')
master, txn = loader.discover_seeders()
print('MASTER:', [(s.priority, s.module) for s in master])
print('TXN:', [(s.priority, s.module) for s in txn])
"

# 4. Run specific phase
demostackkit seed food_processing --phase master
demostackkit seed food_processing --phase transactions

# 5. Full reset & reseed (deterministic)
demostackkit reset food_processing --confirm
demostackkit seed food_processing --phase all
```

---

## 📝 Notes for Agent

1. **Start with Phase 1** (Shared QMS seeders) - these are prerequisites for ALL scenarios
2. **Use existing patterns** - Study `215_incoming_qc.py`, `24_work_orders.py`, `28_payment_entries.py` for script generation patterns
3. **Test each seeder** immediately after creation with `make test-unit`
4. **Update this tracker** after each scenario - change ⏳ to 🔄 to ✅
5. **Traceability is non-negotiable** - Every scenario must pass all 6 validation sections
6. **Run lint before declaring done** - `make lint` must pass
7. **Commit incrementally** - Each scenario can be a separate commit

---

## 🎯 Success Criteria (Definition of Done)

- [ ] All 13 scenarios implemented and verified (10 core + 3 bonus client demos)
- [ ] All 8 shared QMS seeders created in `demostackkit/seeders/02_transactions/`
- [ ] Industry QMS seeders migrated to shared layer (priorities 231-235)
- [ ] All unit tests pass (`make test-unit`)
- [ ] Lint clean (`make lint`)
- [ ] Full deterministic seed run works (`demostackkit reset + seed`)
- [ ] All 6 traceability validations pass for each scenario
- [ ] This tracker shows ✅ for all 13 scenarios
- [ ] Demo scripts from each scenario executable in ERPNext UI

---

*Generated for DemoStackKit food_processing industry - 100% real demo data implementation*
*Last Updated: 2027-01-02*