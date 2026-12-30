from __future__ import annotations

import pytest

from demostackkit.seeder.manifest import ManifestCleaner, SeedManifest


class FakeClient:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def execute(self, python_expr: str):
        self.calls.append(python_expr)
        return True


@pytest.mark.integration
def test_manifest_round_trip_and_duplicate_protection(tmp_path) -> None:
    path = tmp_path / ".demostackkit" / "seed-manifest.json"
    manifest = SeedManifest("garment", "garment.localhost")
    manifest.add("Customer", "CUST-1", "master", "customer-1")
    manifest.add("Customer", "CUST-1", "master", "customer-1")
    manifest.save(path)
    loaded = SeedManifest.load(path)
    assert len(loaded.records) == 1
    assert loaded.records[0].name == "CUST-1"


@pytest.mark.integration
def test_manifest_cleanup_is_dry_run_by_default_and_reverse_order() -> None:
    manifest = SeedManifest("garment", "garment.localhost")
    manifest.add("Customer", "CUST-1", "master")
    manifest.add("Sales Order", "SO-1", "transactions")
    client = FakeClient()
    cleaner = ManifestCleaner(client)
    output = cleaner.cleanup(manifest)
    assert output[0] == "DRY-RUN Sales Order: SO-1"
    assert client.calls == []


@pytest.mark.integration
def test_manifest_cleanup_deletes_only_tracked_records() -> None:
    manifest = SeedManifest("garment", "garment.localhost")
    manifest.add("Customer", "CUST-1", "master")
    client = FakeClient()
    output = ManifestCleaner(client).cleanup(manifest, dry_run=False)
    assert output == ["DELETED Customer: CUST-1"]
    assert "frappe.delete_doc" in client.calls[0]
