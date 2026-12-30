from __future__ import annotations

import pytest

from demostackkit.seeder.engine import DynamicSeedEngine
from demostackkit.seeder.manifest import SeedManifest
from demostackkit.seeder.schema import DocTypeSchema, FieldSchema
from demostackkit.seeder.strategies import MasterDataStrategy, TransactionDataStrategy


class FixedRandom:
    def choice(self, values):
        return values[0]

    def randint(self, a, b):
        return a

    def uniform(self, a, b):
        return a


class FakeClient:
    def __init__(self, fail_on: int | None = None) -> None:
        self.calls: list[str] = []
        self.fail_on = fail_on

    def execute(self, python_expr: str):
        self.calls.append(python_expr)
        if self.fail_on and len(self.calls) == self.fail_on:
            raise RuntimeError("controller rejected document")
        return f"DOC-{len(self.calls):04d}"


@pytest.mark.integration
def test_dynamic_engine_inserts_documents_and_tracks_manifest() -> None:
    client = FakeClient()
    manifest = SeedManifest("test", "test.localhost")
    engine = DynamicSeedEngine(
        client, MasterDataStrategy(FixedRandom()), TransactionDataStrategy(FixedRandom()), manifest
    )
    schema = DocTypeSchema(
        "Customer", "Selling", False, False, "",
        (FieldSchema("customer_name", "Customer Name", "Data", required=True),),
    )
    result = engine.generate(schema, 3, phase="master")
    assert result.succeeded == 3
    assert result.errors == []
    assert len(manifest.records) == 3
    assert all('"doctype": "Customer"' in call for call in client.calls)


@pytest.mark.integration
def test_dynamic_engine_skips_unresolved_links_without_inserting() -> None:
    client = FakeClient()
    manifest = SeedManifest("test", "test.localhost")
    engine = DynamicSeedEngine(
        client, MasterDataStrategy(FixedRandom()), TransactionDataStrategy(FixedRandom()), manifest
    )
    schema = DocTypeSchema(
        "Customer", "Selling", False, False, "",
        (FieldSchema("territory", "Territory", "Link", options="Territory", required=True),),
    )
    result = engine.generate(schema, 2, phase="master")
    assert result.succeeded == 0
    assert len(result.skipped) == 2
    assert client.calls == []
    assert manifest.records == []


@pytest.mark.integration
def test_dynamic_engine_reports_controller_failures_without_manifest_entries() -> None:
    client = FakeClient(fail_on=2)
    manifest = SeedManifest("test", "test.localhost")
    engine = DynamicSeedEngine(
        client, MasterDataStrategy(FixedRandom()), TransactionDataStrategy(FixedRandom()), manifest
    )
    schema = DocTypeSchema(
        "Customer", "Selling", False, False, "",
        (FieldSchema("customer_name", "Customer Name", "Data", required=True),),
    )
    result = engine.generate(schema, 3, phase="master")
    assert result.succeeded == 2
    assert len(result.errors) == 1
    assert len(manifest.records) == 2


@pytest.mark.integration
def test_dynamic_engine_rejects_invalid_phase_and_count() -> None:
    engine = DynamicSeedEngine(
        FakeClient(), MasterDataStrategy(FixedRandom()), TransactionDataStrategy(FixedRandom()),
        SeedManifest("test", "test.localhost"),
    )
    schema = DocTypeSchema("Customer", "Selling", False, False, "")
    with pytest.raises(ValueError, match="count"):
        engine.generate(schema, -1, phase="master")
    with pytest.raises(ValueError, match="phase"):
        engine.generate(schema, 1, phase="all")
