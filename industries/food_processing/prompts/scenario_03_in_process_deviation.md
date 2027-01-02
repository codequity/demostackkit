# Scenario 3: In-Process Deviation & Real-Time CAPA

## Business Story
> "During production, a critical parameter drifts. Show how operators detect it, raise NC, implement correction, and verify."

---

## Demo Objective
Demonstrate **shop floor quality control** - patrol/first-article inspections detecting deviations mid-production, immediate containment, root cause analysis, correction, and verification through re-inspection.

---

## Seeders Required (Execution Order)

| Priority | Seeder File | Type | Purpose |
|----------|-------------|------|---------|
| 215 | Production (Work Order) | Transaction | WO for 2000kg Potato Chips, batch **CHP-2024-012** |
| 215 | Production (Job Cards) | Transaction | JC for Frying operation (QC operation) |
| **217** | **In-Process QC - Patrol (Shared)** | **Transaction** | **Patrol QI on Frying: Oil temp 195°C (spec 180±5), Moisture 3.2% (spec 1.5-2.5%) → REJECTED** |
| **232** | **Non Conformance (Shared)** | **Transaction** | **NC: "Frying oil temperature excursion - batch CHP-2024-012"** |
| **233** | **Quality Action - Corrective (Shared)** | **Transaction** | **CA: "Oil temp controller recalibrated; batch quarantined; 100% re-inspection"** |
| **233** | **Quality Action - Preventive (Shared)** | **Transaction** | **PA: "Installed continuous oil temp monitoring with alarms"** |
| 215 | Production (Job Card Completion - Rework) | Transaction | JC completed after correction, re-work QI PASSED |
| **230** | **Outgoing QC (Shared)** | **Transaction** | **Final QI on re-worked batch: All params OK → ACCEPTED** |

---

## Demo Script (Click Path)

### 1. Work Order with In-Process Deviation
```
Work Order: WO-2024-012 (Potato Chips 2000kg, batch CHP-2024-012)
└── Job Cards:
    ├── JC-SLICING (Completed ✅)
    ├── JC-FRYING (In Progress → On Hold)
    │   ├── Operation: Slicing, Frying & Seasoning
    │   ├── Workstation: Frying & Seasoning Line
    │   ├── In-Process QI (Patrol): QI-IP-2024-012
    │   │   ├── Inspection Type: In-Process
    │   │   ├── Status: Submitted
    │   │   ├── Business Status: Rejected
    │   │   ├── Readings:
    │   │   │   ├── Oil Temperature: 195°C (Spec: 180±5°C) ❌ CRITICAL
    │   │   │   ├── Product Moisture: 3.2% (Spec: 1.5-2.5%) ❌
    │   │   │   └── Oil Quality (TPM): 28% (Spec: <25%) ⚠️
    │   │   └── Inspector: Shift Quality Technician
    │   └── Action: JOB CARD ON HOLD - Deviation detected
    └── JC-FILLING (Not Started)
```

### 2. Non-Conformance from Patrol QI
```
Non Conformance: NC-2024-012
├── Subject: "Frying oil temperature excursion - batch CHP-2024-012"
├── Type: Process
├── Severity: Major
├── Status: Open → Under Investigation → Resolved
├── Source: In-Process Quality Inspection QI-IP-2024-012
├── Process Owner: Production Shift Supervisor
├── Details: "Patrol inspection detected oil temperature 195°C (spec 180±5°C) on Frying line. Batch CHP-2024-012 (2000kg) quarantined. Product moisture 3.2% exceeds 2.5% max. Oil TPM 28% indicates degraded oil."
├── Corrective Action: "Oil temp controller recalibrated; batch quarantined; 100% re-inspection."
├── Preventive Action: "Installed continuous oil temp monitoring with alarms."
└── DocStatus: Submitted
```

### 3. Corrective & Preventive Actions
```
Corrective Action: QA-CA-2024-012
├── Type: Corrective
├── Linked NC: NC-2024-012
├── Responsible: Maintenance Engineer
├── Completion By: +2 days
├── Resolution: "Oil temperature controller PID recalibrated. Thermocouple replaced. Batch CHP-2024-012 100% re-inspected: 15/15 samples pass moisture spec. Batch released."
└── Verification: In-Process QI QI-IP-2024-012-R (Re-work) → ALL PASS

Preventive Action: QA-PA-2024-012
├── Type: Preventive
├── Linked NC: NC-2024-012
├── Responsible: Engineering Manager
├── Completion By: +14 days
├── Resolution: "Installed continuous oil temperature monitoring system with real-time alarms at 185°C/175°C thresholds. Integrated with MES for automatic line stop. Updated preventive maintenance schedule for temp controllers (monthly calibration)."
```

### 4. Rework & Verification
```
Job Card: JC-FRYING (Rework)
├── Status: Completed (after correction)
├── In-Process QI (Re-work): QI-IP-2024-012-R
│   ├── Inspection Type: In-Process
│   ├── Status: Submitted
│   ├── Business Status: Accepted
│   ├── Readings:
│   │   ├── Oil Temperature: 181°C (Spec: 180±5°C) ✅
│   │   ├── Product Moisture: 2.1% (Spec: 1.5-2.5%) ✅
│   │   └── Oil Quality (TPM): 22% (Spec: <25%) ✅
│   └── Inspector: Shift Quality Technician
└── Batch Status: Released from quarantine
```

### 5. Final Outgoing QC
```
Quality Inspection: QI-OUT-2024-012
├── Inspection Type: Outgoing
├── Reference: Delivery Note DN-2024-012
├── Batch: CHP-2024-012 (re-worked)
├── Status: Submitted
├── Business Status: Accepted
├── Readings:
│   ├── Moisture: 1.8% (Spec: 1-2.5%) ✅
│   ├── Oil Content: 32% (Spec: 30-35%) ✅
│   ├── Salt: 1.5% (Spec: 1.3-1.7%) ✅
│   ├── Color (L*a*b*): 62/8/32 (Spec: 60±5/10±3/30±5) ✅
│   └── Seal Integrity: PASS ✅
└── Result: Batch CHP-2024-012 RELEASED FOR SHIPMENT
```

---

## Data Requirements

### Master Data
```yaml
# items.csv:
- Potato Chips 50g (FG): batch_tracking=1
- Potatoes (RM): batch_tracking=1
- Frying Oil (RM): batch_tracking=1
- Seasoning Blend (RM)

# Operations (08_operations.py):
- "Slicing, Frying & Seasoning" → QC Operation with In-Process template
```

### Cache Keys (set by master seeders)
```python
# 08_operations.py:
self.ctx.cache_set("qc_operation_name", "Slicing, Frying & Seasoning")
self.ctx.cache_set("qc_inspection_parameters", [
    ("Oil Temperature (°C)", 175, 185),
    ("Product Moisture (%)", 1.5, 2.5),
    ("Oil TPM (%)", 0, 25),
])

# For Patrol/In-Process QI (NEW):
self.ctx.cache_set("qi_parameters_in_process", [
    ("Oil Temperature (°C)", 175, 185),
    ("Product Moisture (%)", 1.5, 2.5),
    ("Oil TPM (%)", 0, 25),
    ("Oil FFA (%)", 0, 1.0),
])

# 20_quality_procedure.py:
self.ctx.cache_set("quality_procedure_names", ["In-Process Inspection Procedure"])

# 11_employees.py:
self.ctx.cache_set("employee_names", ["Shift Quality Technician", "Production Shift Supervisor", "Maintenance Engineer", "Engineering Manager"])
```

---

## Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| 1 | Patrol/In-Process QI at priority 217 (shared) | `grep priority demostackkit/seeders/02_transactions/217_in_process_quality_inspections.py` |
| 2 | Deviation detected mid-production (not at end) | QI-IP-2024-012 on JC-FRYING while JC in progress |
| 3 | NC raised from In-Process QI (not just Outgoing) | NC source = QI-IP-2024-012 |
| 4 | Corrective Action implemented & verified via re-inspection | QA-CA-2024-012 resolution references QI-IP-2024-012-R |
| 5 | Preventive Action addresses systemic fix | QA-PA-2024-012 → continuous monitoring + PM schedule |
| 6 | Batch quarantined → reworked → released | JC-FRYING: On Hold → Completed; Batch status flow |
| 7 | Outgoing QI passes on re-worked batch | QI-OUT-2024-012 all readings in spec |
| 8 | DocStatus equal distribution | All QI, NC, CA, PA have Draft/Submitted/Cancelled mix |

---

## New/Updated Seeders

| Priority | File | Status |
|----------|------|--------|
| 217 | `demostackkit/seeders/02_transactions/217_in_process_quality_inspections.py` | **NEW - Shared** |
| 215 | `demostackkit/seeders/02_transactions/215_production.py` | **Update** - Ensure patrol QI created (not just Job Card QI) |
| 232 | `demostackkit/seeders/02_transactions/232_non_conformances.py` | **Shared** - Accept In-Process QI as source |
| 233 | `demostackkit/seeders/02_transactions/233_quality_actions.py` | **Shared** - Link to In-Process QI for verification |
| 230 | `demostackkit/seeders/02_transactions/230_outgoing_quality_inspections.py` | **Shared** - Final verification |

---

## Unit Tests

```python
def test_scenario_3_in_process_deviation():
    """Verify patrol QI → NC → CAPA → rework → verification flow."""
    # 1. In-Process QI (priority 217) REJECTED on active Job Card
    # 2. NC created with source = In-Process QI
    # 3. Corrective Action linked to NC, resolution references re-work QI
    # 4. Preventive Action is systemic (monitoring + PM)
    # 5. Job Card completed after correction with new QI PASSED
    # 6. Outgoing QI on same batch PASSES
    # 7. Batch was quarantined (Quality Hold warehouse) during NC
```

---

## Traceability Validation Steps

### Deviation Traceability (Detection → Containment)
```
1. Open Work Order: WO-2024-012 (Potato Chips, batch CHP-2024-012)
   → Job Cards tab: JC-FRYING status = On Hold
   → Click JC-FRYING
   
2. Job Card: JC-FRYING
   → Operations: Slicing, Frying & Seasoning
   → Workstation: Frying & Seasoning Line
   → Quality Inspections: QI-IP-2024-012 (Patrol)
   → Click QI-IP-2024-012
   
3. In-Process QI: QI-IP-2024-012
   → Inspection Type: In-Process
   → Business Status: Rejected
   → Readings: Oil Temp 195°C (FAIL), Moisture 3.2% (FAIL), TPM 28% (WARN)
   → Inspector: Shift Quality Technician
   → Timestamp: 2024-03-15 10:23 (During production)
   → This proves: Deviation detected MID-PRODUCTION, not at end
```

### NC → CAPA → Verification Traceability
```
1. Non Conformance: NC-2024-012
   → Source: QI-IP-2024-012 (In-Process QI)
   → Linked Batch: CHP-2024-012
   → Root Cause: Oil temp controller drift
   → Click Corrective Action: QA-CA-2024-012
   
2. Corrective Action: QA-CA-2024-012
   → Resolution: "Controller recalibrated; 100% re-inspection"
   → Verification Reference: QI-IP-2024-012-R (Re-work QI)
   → Click QI-IP-2024-012-R
   
3. Re-work QI: QI-IP-2024-012-R
   → Same Job Card: JC-FRYING
   → Readings: Oil Temp 181°C ✅, Moisture 2.1% ✅, TPM 22% ✅
   → Business Status: Accepted
   → This proves: Correction VERIFIED by re-inspection
```

### Batch Status Flow Traceability
```
Batch: CHP-2024-012 (Potato Chips 2000kg)

Timeline:
1. 2024-03-15 08:00 - WO-2024-012 Started
2. 2024-03-15 10:23 - QI-IP-2024-012 REJECTED → Batch to Quality Hold
3. 2024-03-15 10:45 - JC-FRYING On Hold, Quarantine Warehouse
4. 2024-03-16 09:00 - CA: Controller recalibrated (QA-CA-2024-012)
5. 2024-03-16 10:00 - QI-IP-2024-012-R (Re-work) ALL PASS
6. 2024-03-16 10:30 - JC-FRYING Completed, Batch released from Hold
7. 2024-03-16 14:00 - QI-OUT-2024-012 (Outgoing) ALL PASS
8. 2024-03-17 09:00 - DN-2024-012 Shipped

Stock Ledger Verification:
→ Quality Hold Warehouse: +2000kg (2024-03-15 10:45)
→ Quality Hold Warehouse: -2000kg (2024-03-16 10:30)
→ FG Warehouse: +2000kg (2024-03-16 10:30)
→ FG Warehouse: -2000kg (2024-03-17 09:00 DN)
→ Net: Zero in Hold, 2000kg produced & shipped
```

### Preventive Action Traceability
```
PA: QA-PA-2024-012 → "Continuous oil temp monitoring with alarms"
    ├── System: MES integration with temp sensors
    ├── Alarms: 185°C (Warning), 175°C (Critical - Auto line stop)
    ├── PM Schedule: Monthly temp controller calibration
    ├── Verification: Next patrol QI shows stable 180-182°C
    └── KPI: Zero oil temp excursions in 6 months
```

---

## Demo Talking Points

1. **"Real-time detection"** - Patrol inspections catch drift before full batch lost
2. **"Containment in minutes"** - Job Card auto-hold, batch to Quality Hold
3. **"Data-driven correction"** - Recalibration verified by 100% re-inspection
4. **"Systemic prevention"** - Not just fix, but monitoring + PM schedule
5. **"Rework traceability"** - Original QI + Re-work QI both visible
6. **"Operator empowerment"** - Shift tech raises, supervisor owns, engineer fixes
7. **"No shipment without verification"** - Outgoing QI final gate
8. **"Batch status timeline"** - Quality Hold → Release → Ship fully auditable
9. **"Preventive = Systemic"** - MES alarms + PM schedule = sustainable fix