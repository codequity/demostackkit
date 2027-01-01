"""Seeder: Project Types, Task Types and Project Templates for Food Processing."""

from __future__ import annotations

from demostackkit.seeder.project_seeders import ProjectTemplateSeeder as _ProjectTemplateSeederBase

PROJECT_TYPES = [
    {
        "project_type": "Production Line Improvement",
        "description": "Capacity expansion and efficiency projects for manufacturing lines",
    },
    {
        "project_type": "Quality Certification",
        "description": "Food safety and quality management system certifications",
    },
    {
        "project_type": "Packaging Automation",
        "description": "Automation and robotics for packaging operations",
    },
    {
        "project_type": "Energy Efficiency",
        "description": "Cold storage and utility optimization projects",
    },
]

TASK_TYPES = [
    {"name": "Planning", "description": "Scoping, budgeting and scheduling", "weight": 1},
    {"name": "Procurement", "description": "Equipment and material sourcing", "weight": 2},
    {"name": "Installation", "description": "Equipment installation and commissioning", "weight": 3},
    {"name": "Validation", "description": "Performance testing and validation", "weight": 2},
    {"name": "Training", "description": "Operator training and handover", "weight": 1},
    {"name": "Documentation", "description": "SOP updates and compliance records", "weight": 1},
    {"name": "Audit", "description": "Internal and external audits", "weight": 2},
]

TEMPLATES = [
    {
        "name": "Production Line Upgrade",
        "project_type": "Production Line Improvement",
        "phases": [
            {
                "subject": "Analysis & Planning",
                "tasks": [
                    {"subject": "Current State Analysis", "type": "Planning", "start": 0, "duration": 10},
                    {"subject": "Bottleneck Identification", "type": "Planning", "start": 10, "duration": 10, "depends_on": ["Current State Analysis"]},
                    {"subject": "Vendor Evaluation", "type": "Procurement", "start": 20, "duration": 15, "depends_on": ["Bottleneck Identification"]},
                    {"subject": "Layout Redesign", "type": "Planning", "start": 35, "duration": 15, "depends_on": ["Vendor Evaluation"]},
                ],
            },
            {
                "subject": "Procurement & Installation",
                "tasks": [
                    {"subject": "Equipment Procurement", "type": "Procurement", "start": 50, "duration": 30, "depends_on": ["Layout Redesign"]},
                    {"subject": "Site Preparation", "type": "Installation", "start": 80, "duration": 15, "depends_on": ["Equipment Procurement"]},
                    {"subject": "Equipment Installation", "type": "Installation", "start": 95, "duration": 30, "depends_on": ["Site Preparation"]},
                    {"subject": "Commissioning", "type": "Validation", "start": 125, "duration": 15, "depends_on": ["Equipment Installation"]},
                ],
            },
            {
                "subject": "Validation & Handover",
                "tasks": [
                    {"subject": "Performance Validation", "type": "Validation", "start": 140, "duration": 15, "depends_on": ["Commissioning"]},
                    {"subject": "SOP Update", "type": "Documentation", "start": 155, "duration": 10, "depends_on": ["Performance Validation"]},
                    {"subject": "Operator Training", "type": "Training", "start": 165, "duration": 10, "depends_on": ["SOP Update"]},
                    {"subject": "Project Handover", "type": "Documentation", "start": 175, "duration": 5, "depends_on": ["Operator Training"]},
                ],
            },
        ],
    },
    {
        "name": "Food Safety Certification",
        "project_type": "Quality Certification",
        "phases": [
            {
                "subject": "Gap Analysis & Planning",
                "tasks": [
                    {"subject": "Gap Analysis", "type": "Planning", "start": 0, "duration": 20},
                    {"subject": "HACCP Plan Revision", "type": "Planning", "start": 20, "duration": 20, "depends_on": ["Gap Analysis"]},
                    {"subject": "PRP Documentation", "type": "Documentation", "start": 40, "duration": 30, "depends_on": ["HACCP Plan Revision"]},
                ],
            },
            {
                "subject": "Implementation",
                "tasks": [
                    {"subject": "Internal Auditor Training", "type": "Training", "start": 70, "duration": 10, "depends_on": ["PRP Documentation"]},
                    {"subject": "Internal Audit", "type": "Audit", "start": 80, "duration": 20, "depends_on": ["Internal Auditor Training"]},
                    {"subject": "Management Review", "type": "Audit", "start": 100, "duration": 10, "depends_on": ["Internal Audit"]},
                ],
            },
            {
                "subject": "Certification Audit",
                "tasks": [
                    {"subject": "Stage 1 Audit", "type": "Audit", "start": 110, "duration": 10, "depends_on": ["Management Review"]},
                    {"subject": "Stage 2 Audit", "type": "Audit", "start": 120, "duration": 10, "depends_on": ["Stage 1 Audit"]},
                    {"subject": "Certification Achieved", "type": "Documentation", "start": 130, "duration": 5, "depends_on": ["Stage 2 Audit"]},
                ],
            },
        ],
    },
    {
        "name": "Packaging Automation Deployment",
        "project_type": "Packaging Automation",
        "phases": [
            {
                "subject": "Requirements & Vendor Selection",
                "tasks": [
                    {"subject": "Requirements Definition", "type": "Planning", "start": 0, "duration": 10},
                    {"subject": "RFP & Vendor Selection", "type": "Procurement", "start": 10, "duration": 20, "depends_on": ["Requirements Definition"]},
                ],
            },
            {
                "subject": "Procurement & Installation",
                "tasks": [
                    {"subject": "Equipment Procurement & FAT", "type": "Procurement", "start": 30, "duration": 30, "depends_on": ["RFP & Vendor Selection"]},
                    {"subject": "Site Preparation & Utilities", "type": "Installation", "start": 60, "duration": 15, "depends_on": ["Equipment Procurement & FAT"]},
                    {"subject": "Installation & Integration", "type": "Installation", "start": 75, "duration": 30, "depends_on": ["Site Preparation & Utilities"]},
                    {"subject": "MES Integration", "type": "Validation", "start": 105, "duration": 20, "depends_on": ["Installation & Integration"]},
                ],
            },
            {
                "subject": "Validation & Handover",
                "tasks": [
                    {"subject": "SAT & Validation", "type": "Validation", "start": 125, "duration": 15, "depends_on": ["MES Integration"]},
                    {"subject": "Operator Training", "type": "Training", "start": 140, "duration": 10, "depends_on": ["SAT & Validation"]},
                    {"subject": "Project Handover", "type": "Documentation", "start": 150, "duration": 5, "depends_on": ["Operator Training"]},
                ],
            },
        ],
    },
    {
        "name": "Cold Storage Energy Optimization",
        "project_type": "Energy Efficiency",
        "phases": [
            {
                "subject": "Audit & Design",
                "tasks": [
                    {"subject": "Energy Audit & Baseline", "type": "Planning", "start": 0, "duration": 10},
                    {"subject": "VFD Specification", "type": "Procurement", "start": 10, "duration": 15, "depends_on": ["Energy Audit & Baseline"]},
                    {"subject": "Smart Controls Design", "type": "Planning", "start": 25, "duration": 15, "depends_on": ["VFD Specification"]},
                    {"subject": "Insulation Upgrade Plan", "type": "Planning", "start": 40, "duration": 15, "depends_on": ["Smart Controls Design"]},
                ],
            },
            {
                "subject": "Implementation",
                "tasks": [
                    {"subject": "Insulation Upgrade", "type": "Installation", "start": 55, "duration": 25, "depends_on": ["Insulation Upgrade Plan"]},
                    {"subject": "VFD Installation", "type": "Installation", "start": 80, "duration": 20, "depends_on": ["Insulation Upgrade"]},
                    {"subject": "Smart Controls Deployment", "type": "Installation", "start": 100, "duration": 15, "depends_on": ["VFD Installation"]},
                    {"subject": "IoT Sensor Deployment", "type": "Validation", "start": 115, "duration": 15, "depends_on": ["Smart Controls Deployment"]},
                ],
            },
            {
                "subject": "Verification",
                "tasks": [
                    {"subject": "Performance Verification", "type": "Validation", "start": 130, "duration": 15, "depends_on": ["IoT Sensor Deployment"]},
                    {"subject": "ROI Report", "type": "Documentation", "start": 145, "duration": 5, "depends_on": ["Performance Verification"]},
                ],
            },
        ],
    },
]

class ProjectTemplateSeeder(_ProjectTemplateSeederBase):
    label = "Food Processing Project Templates"
    PROJECT_TYPES = PROJECT_TYPES
    TASK_TYPES = TASK_TYPES
    TEMPLATES = TEMPLATES
