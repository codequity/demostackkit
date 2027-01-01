"""Unit tests for food-processing master-data completeness seeders."""

from __future__ import annotations

from _seeder_harness import REPO_ROOT, load_seeder_class, run_seeder

INDUSTRY = REPO_ROOT / "industries" / "food_processing"


def test_party_contact_address_seeder_populates_complete_profiles():
    path = INDUSTRY / "seeders" / "01_master" / "15_contacts_addresses.py"
    cls = load_seeder_class(path, "FoodPartyContactAddressSeeder")
    assert cls.priority == 56
    script = run_seeder(cls, INDUSTRY)
    for token in (
        "Contact",
        "Address",
        "Salutation",
        "designation",
        "email_ids",
        "phone_nos",
        "address_line1",
        "city",
        "state",
        "pincode",
        "Dynamic Link",
        "customer_primary_contact",
    ):
        assert token in script


def test_employee_profile_seeder_populates_contact_fields():
    path = INDUSTRY / "seeders" / "01_master" / "17_employee_profiles.py"
    cls = load_seeder_class(path, "EmployeeProfileSeeder")
    script = run_seeder(cls, INDUSTRY)
    for token in ("cell_number", "personal_email", "company_email", "prefered_contact_email"):
        assert token in script


def test_master_data_audit_covers_food_processing_master_doctypes():
    path = INDUSTRY / "seeders" / "01_master" / "18_master_data_quality.py"
    cls = load_seeder_class(path, "FoodMasterDataQualitySeeder")
    script = run_seeder(cls, INDUSTRY)
    for dt in (
        "Customer",
        "Supplier",
        "Item",
        "Contact",
        "Address",
        "Employee",
        "Workstation",
        "Operation",
        "Routing",
        "BOM",
    ):
        assert "'" + dt + "'" in script
