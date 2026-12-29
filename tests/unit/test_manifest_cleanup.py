from __future__ import annotations

from types import SimpleNamespace

import pytest

from demostackkit.seeder.dynamic.manifest import (
    cleanup_candidates,
    new_manifest,
    record_created,
    validate_manifest,
)


def test_new_manifest_contains_site_scoped_versioned_metadata():
    manifest = new_manifest("demo.local", "db-demo", "demo-run-1")
    assert manifest["manifest_version"] == 1
    assert manifest["site"] == "demo.local"
    assert manifest["database"] == "db-demo"
    assert manifest["run_id"] == "demo-run-1"
    assert manifest["status"] == "running"
    assert manifest["records"] == []


def test_record_created_owns_only_new_documents_and_deduplicates():
    manifest = new_manifest("demo.local", "db-demo", "demo-run-1")
    record_created(
        manifest,
        SimpleNamespace(doctype="Customer", name="C-1", created=False, submitted=False),
    )
    record_created(
        manifest,
        SimpleNamespace(doctype="Customer", name="", created=True, submitted=False),
    )
    created = SimpleNamespace(doctype="Customer", name="C-1", created=True, submitted=True)
    record_created(manifest, created)
    record_created(manifest, created)
    assert manifest["records"] == [
        {
            "doctype": "Customer",
            "name": "C-1",
            "created_by_demostackkit": True,
            "submitted": True,
            "status": "created",
        }
    ]


def test_validate_manifest_rejects_wrong_version_and_wrong_site():
    with pytest.raises(ValueError, match="Unsupported"):
        validate_manifest({}, site="demo.local")
    manifest = new_manifest("other.local", "db-demo", "demo-run-1")
    with pytest.raises(ValueError, match="belongs to site"):
        validate_manifest(manifest, site="demo.local")


@pytest.mark.parametrize(
    "records",
    [
        "not-a-list",
        [None],
        [{"doctype": "Customer", "name": "C-1", "created_by_demostackkit": False}],
        [{"doctype": "Customer", "created_by_demostackkit": True}],
    ],
)
def test_validate_manifest_rejects_malformed_or_unowned_records(records):
    manifest = new_manifest("demo.local", "db-demo", "demo-run-1")
    manifest["records"] = records
    with pytest.raises(ValueError):
        validate_manifest(manifest, site="demo.local")


def test_cleanup_candidates_are_reverse_order_and_only_created_owned_records():
    manifest = new_manifest("demo.local", "db-demo", "demo-run-1")
    manifest["records"] = [
        {
            "doctype": "Company",
            "name": "CO-1",
            "created_by_demostackkit": True,
            "status": "created",
        },
        {
            "doctype": "Customer",
            "name": "C-1",
            "created_by_demostackkit": True,
            "status": "created",
        },
        {
            "doctype": "Supplier",
            "name": "S-1",
            "created_by_demostackkit": False,
            "status": "created",
        },
        {"doctype": "Item", "name": "I-1", "created_by_demostackkit": True, "status": "deleted"},
        {
            "doctype": "Warehouse",
            "name": "W-1",
            "created_by_demostackkit": True,
            "status": "cleanup_failed",
        },
    ]
    assert [(item["doctype"], item["name"]) for item in cleanup_candidates(manifest)] == [
        ("Warehouse", "W-1"),
        ("Customer", "C-1"),
        ("Company", "CO-1"),
    ]
