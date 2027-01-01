"""Food Processing project blueprints: four live initiatives plus one template instantiation."""
from __future__ import annotations

from demostackkit.seeder.project_seeders import ProjectSeeder as _ProjectSeederBase

PROJECT_BLUEPRINTS = [
    {
        "name": "Mango Juice Production Line Improvement",
        "project_type": "Production Line Improvement",
        "priority": "High",
        "start_offset_days": -82,
        "notes": "Upgrade pulping line capacity from 2000 to 3500 L/hr. Install inline Brix monitor. Reduce changeover time by 40%.",
        "phases": [
            {
                "subject": "Analysis & Planning",
                "designation": "Production Manager",
                "tasks": [
                    {"subject": "Current State Analysis & Bottleneck Identification", "type": "Planning", "start": 0, "duration": 10, "designation": "Production Manager", "priority": "High", "hours": 40, "status": "Completed"},
                    {"subject": "Vendor Evaluation for High-Capacity Pulper", "type": "Procurement", "start": 10, "duration": 15, "depends_on": ["Current State Analysis & Bottleneck Identification"], "designation": "Procurement Manager", "priority": "High", "hours": 60, "status": "Completed"},
                    {"subject": "Inline Brix Monitor Specification & Procurement", "type": "Procurement", "start": 25, "duration": 10, "depends_on": ["Current State Analysis & Bottleneck Identification"], "designation": "Quality Assurance Manager", "priority": "Medium", "hours": 30, "status": "Completed"},
                    {"subject": "Line Layout Redesign & Civil Work", "type": "Planning", "start": 25, "duration": 20, "depends_on": ["Vendor Evaluation for High-Capacity Pulper"], "designation": "Maintenance Manager", "priority": "High", "hours": 120, "status": "Completed"},
                ],
            },
            {
                "subject": "Procurement & Installation",
                "designation": "Maintenance Manager",
                "tasks": [
                    {"subject": "Equipment Procurement & Factory Acceptance Test", "type": "Procurement", "start": 45, "duration": 30, "depends_on": ["Line Layout Redesign & Civil Work"], "designation": "Procurement Manager", "priority": "High", "hours": 80, "status": "Completed"},
                    {"subject": "Site Preparation & Utilities", "type": "Installation", "start": 75, "duration": 15, "depends_on": ["Equipment Procurement & Factory Acceptance Test"], "designation": "Maintenance Manager", "priority": "High", "hours": 40, "status": "Working"},
                    {"subject": "Equipment Installation & Commissioning", "type": "Installation", "start": 90, "duration": 25, "depends_on": ["Site Preparation & Utilities"], "designation": "Maintenance Manager", "priority": "High", "hours": 80, "status": "Open"},
                    {"subject": "Inline Brix Monitor Integration", "type": "Installation", "start": 115, "duration": 10, "depends_on": ["Equipment Installation & Commissioning"], "designation": "Electrical Technician", "priority": "Medium", "hours": 30, "status": "Open"},
                ],
            },
            {
                "subject": "Validation & Handover",
                "designation": "Quality Assurance Manager",
                "tasks": [
                    {"subject": "Performance Validation & SOP Update", "type": "Validation", "start": 125, "duration": 15, "depends_on": ["Equipment Installation & Commissioning", "Inline Brix Monitor Integration"], "designation": "Quality Assurance Manager", "priority": "High", "hours": 40, "status": "Open"},
                    {"subject": "Operator Training & Handover", "type": "Training", "start": 140, "duration": 10, "depends_on": ["Performance Validation & SOP Update"], "designation": "Shift Supervisor", "priority": "Medium", "hours": 24, "status": "Open"},
                ],
            },
        ],
    },
    {
        "name": "Food Safety & Quality Certification (FSSC 22000)",
        "project_type": "Quality Certification",
        "priority": "High",
        "start_offset_days": -90,
        "notes": "Achieve FSSC 22000 certification for all three product lines. Includes gap analysis, documentation, training, and audit.",
        "phases": [
            {
                "subject": "Gap Analysis & Planning",
                "designation": "Quality Assurance Manager",
                "tasks": [
                    {"subject": "Gap Analysis against FSSC 22000 Requirements", "type": "Planning", "start": 0, "duration": 20, "designation": "Quality Assurance Manager", "priority": "High", "hours": 80, "status": "Completed"},
                    {"subject": "HACCP Plan Revision & Validation", "type": "Planning", "start": 20, "duration": 20, "depends_on": ["Gap Analysis against FSSC 22000 Requirements"], "designation": "Food Safety Officer", "priority": "High", "hours": 60, "status": "Completed"},
                    {"subject": "PRP Documentation & Implementation", "type": "Documentation", "start": 40, "duration": 30, "depends_on": ["HACCP Plan Revision & Validation"], "designation": "Microbiologist", "priority": "High", "hours": 120, "status": "Completed"},
                ],
            },
            {
                "subject": "Implementation & Internal Audit",
                "designation": "Quality Assurance Manager",
                "tasks": [
                    {"subject": "Internal Auditor Training", "type": "Training", "start": 70, "duration": 10, "depends_on": ["PRP Documentation & Implementation"], "designation": "Quality Assurance Manager", "priority": "Medium", "hours": 40, "status": "Overdue"},
                    {"subject": "Internal Audit & Management Review", "type": "Audit", "start": 80, "duration": 20, "depends_on": ["Internal Auditor Training"], "designation": "Quality Assurance Manager", "priority": "High", "hours": 60, "status": "Open"},
                ],
            },
            {
                "subject": "Certification Audit",
                "designation": "Quality Assurance Manager",
                "tasks": [
                    {"subject": "Stage 1 Certification Audit", "type": "Audit", "start": 100, "duration": 5, "depends_on": ["Internal Audit & Management Review"], "designation": "Quality Assurance Manager", "priority": "High", "hours": 24, "status": "Open"},
                    {"subject": "Stage 2 Certification Audit & Certification", "type": "Audit", "start": 105, "duration": 5, "depends_on": ["Stage 1 Certification Audit"], "designation": "Quality Assurance Manager", "priority": "High", "hours": 24, "status": "Open"},
                ],
            },
        ],
    },
    {
        "name": "Packaging Automation — Case Packer & Palletizer",
        "project_type": "Packaging Automation",
        "priority": "Medium",
        "start_offset_days": -70,
        "notes": "Install robotic case packer and palletizer for finished goods. Reduce manual handling by 80%. Integrate with MES.",
        "phases": [
            {
                "subject": "Requirements & Vendor Selection",
                "designation": "Production Manager",
                "tasks": [
                    {"subject": "Requirements Definition & Layout Planning", "type": "Planning", "start": 0, "duration": 10, "designation": "Production Manager", "priority": "High", "hours": 40, "status": "Completed"},
                    {"subject": "RFP & Vendor Selection", "type": "Procurement", "start": 10, "duration": 20, "depends_on": ["Requirements Definition & Layout Planning"], "designation": "Procurement Manager", "priority": "High", "hours": 60, "status": "Completed"},
                ],
            },
            {
                "subject": "Procurement & Installation",
                "designation": "Maintenance Manager",
                "tasks": [
                    {"subject": "Equipment Procurement & FAT", "type": "Procurement", "start": 30, "duration": 30, "depends_on": ["RFP & Vendor Selection"], "designation": "Procurement Manager", "priority": "High", "hours": 120, "status": "Completed"},
                    {"subject": "Site Preparation & Utilities", "type": "Installation", "start": 60, "duration": 10, "depends_on": ["Equipment Procurement & FAT"], "designation": "Maintenance Manager", "priority": "Medium", "hours": 40, "status": "Working"},
                    {"subject": "Installation, Integration & SAT", "type": "Installation", "start": 70, "duration": 30, "depends_on": ["Site Preparation & Utilities"], "designation": "Maintenance Manager", "priority": "High", "hours": 80, "status": "Pending Review"},
                    {"subject": "MES Integration & Data Exchange", "type": "Validation", "start": 100, "duration": 20, "depends_on": ["Installation, Integration & SAT"], "designation": "Electrical Technician", "priority": "Medium", "hours": 60, "status": "Open"},
                ],
            },
            {
                "subject": "Validation & Handover",
                "designation": "Quality Assurance Manager",
                "tasks": [
                    {"subject": "Validation, Training & Handover", "type": "Validation", "start": 120, "duration": 15, "depends_on": ["MES Integration & Data Exchange"], "designation": "Quality Assurance Manager", "priority": "Medium", "hours": 40, "status": "Open"},
                ],
            },
        ],
    },
    {
        "name": "Cold Storage Optimization & Energy Efficiency",
        "project_type": "Energy Efficiency",
        "priority": "Medium",
        "start_offset_days": -85,
        "notes": "Upgrade cold storage with VFD compressors, smart controls, and thermal insulation. Target 25% energy reduction. Add real-time monitoring.",
        "phases": [
            {
                "subject": "Audit & Design",
                "designation": "Procurement Manager",
                "tasks": [
                    {"subject": "Energy Audit & Baseline Measurement", "type": "Planning", "start": 0, "duration": 10, "designation": "Procurement Manager", "priority": "High", "hours": 40, "status": "Completed"},
                    {"subject": "VFD Compressor Specification & Procurement", "type": "Procurement", "start": 10, "duration": 15, "depends_on": ["Energy Audit & Baseline Measurement"], "designation": "Procurement Manager", "priority": "High", "hours": 60, "status": "Completed"},
                    {"subject": "Smart Control System Design", "type": "Planning", "start": 25, "duration": 15, "depends_on": ["VFD Compressor Specification & Procurement"], "designation": "Electrical Technician", "priority": "Medium", "hours": 40, "status": "Completed"},
                    {"subject": "Insulation Upgrade & Air Curtain Installation Plan", "type": "Planning", "start": 40, "duration": 15, "depends_on": ["Smart Control System Design"], "designation": "Maintenance Manager", "priority": "Medium", "hours": 40, "status": "Completed"},
                ],
            },
            {
                "subject": "Implementation",
                "designation": "Maintenance Manager",
                "tasks": [
                    {"subject": "Insulation Upgrade & Air Curtain Installation", "type": "Installation", "start": 55, "duration": 20, "depends_on": ["Insulation Upgrade & Air Curtain Installation Plan"], "designation": "Maintenance Manager", "priority": "High", "hours": 80, "status": "Cancelled"},
                    {"subject": "VFD Compressor Installation & Commissioning", "type": "Installation", "start": 75, "duration": 20, "depends_on": ["Insulation Upgrade & Air Curtain Installation"], "designation": "Maintenance Manager", "priority": "High", "hours": 60, "status": "Open"},
                    {"subject": "IoT Sensor Deployment & Dashboard", "type": "Validation", "start": 95, "duration": 15, "depends_on": ["VFD Compressor Installation & Commissioning"], "designation": "Electrical Technician", "priority": "Medium", "hours": 40, "status": "Open"},
                ],
            },
            {
                "subject": "Verification",
                "designation": "Procurement Manager",
                "tasks": [
                    {"subject": "Performance Verification & ROI Report", "type": "Validation", "start": 110, "duration": 10, "depends_on": ["IoT Sensor Deployment & Dashboard"], "designation": "Procurement Manager", "priority": "Medium", "hours": 24, "status": "Open"},
                ],
            },
        ],
    },
    {
        "name": "Mango Juice Line 2 — Rapid Deployment",
        "project_type": "Production Line Improvement",
        "priority": "Medium",
        "start_offset_days": -10,
        "duration": 90,
        "template": "Production Line Upgrade",
        "notes": "Second mango juice line deployed from template for rapid scaling.",
    },
]


class ProjectSeeder(_ProjectSeederBase):
    label = "Food Projects"
    PROJECT_BLUEPRINTS = PROJECT_BLUEPRINTS
