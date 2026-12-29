"""Tests for metadata-driven DocType discovery and dependency planning."""
from __future__ import annotations
from dataclasses import dataclass
import random

import pytest

from demostackkit.seeder.dynamic.classifier import DocTypeCategory, DocTypeClassifier
from demostackkit.seeder.dynamic.dependency import DependencyResolver
from demostackkit.seeder.dynamic.discovery import DocTypeDiscovery
from demostackkit.seeder.dynamic.field_generator import FieldGeneratorRegistry, GenerationContext
from demostackkit.seeder.dynamic.metadata import DocTypeInfo, FieldInfo, FrappeMetadataProvider


class FakeProvider:
    def __init__(self, infos: dict[str, DocTypeInfo]):
        self.infos = infos
    def list_doctypes(self) -> list[str]:
        return list(self.infos)
    def get_doctype(self, name: str) -> DocTypeInfo:
        return self.infos[name]


def test_frappe_metadata_provider_extracts_fields_and_caches():
    @dataclass
    class DF:
        fieldname: str
        fieldtype: str
        options: str = ""
        reqd: int = 0
    class Meta:
        module = "Selling"
        fields = [DF("customer", "Link", "Customer", 1)]
        istable = 0
        issingle = 0
        is_submittable = 1
        is_tree = 0
        is_virtual = 0
        autoname = "naming_series:"
    class Frappe:
        calls = 0
        def get_all(self, doctype, pluck=None):
            return ["Sales Order"]
        def get_meta(self, doctype):
            self.calls += 1
            return Meta()
    frappe = Frappe()
    provider = FrappeMetadataProvider(frappe)
    assert provider.list_doctypes() == ["Sales Order"]
    assert provider.get_doctype("Sales Order").fields[0].options == "Customer"
    provider.get_doctype("Sales Order")
    assert frappe.calls == 1
    provider.invalidate("Sales Order")
    provider.get_doctype("Sales Order")
    assert frappe.calls == 2


def test_recursive_discovery_includes_link_and_child_table_dependencies():
    infos = {
        "Sales Order": DocTypeInfo("Sales Order", fields=(
            FieldInfo("customer", "Link", options="Customer", required=True),
            FieldInfo("items", "Table", options="Sales Order Item"),
        )),
        "Customer": DocTypeInfo("Customer", fields=(FieldInfo("territory", "Link", options="Territory"),)),
        "Territory": DocTypeInfo("Territory"),
        "Sales Order Item": DocTypeInfo("Sales Order Item", istable=True, fields=(
            FieldInfo("item_code", "Link", options="Item", required=True),
        )),
        "Item": DocTypeInfo("Item"),
    }
    result = DocTypeDiscovery(FakeProvider(infos)).discover(["Sales Order"])
    assert set(result.plan.doctypes) == set(infos)
    assert result.plan.doctypes.index("Territory") < result.plan.doctypes.index("Customer")
    assert result.plan.doctypes.index("Customer") < result.plan.doctypes.index("Sales Order")
    assert result.categories["Sales Order Item"] == DocTypeCategory.CHILD_TABLE


def test_cycles_are_grouped_instead_of_dropped():
    infos = {
        "Company": DocTypeInfo("Company", fields=(FieldInfo("cost_center", "Link", options="Cost Center"),)),
        "Cost Center": DocTypeInfo("Cost Center", fields=(FieldInfo("company", "Link", options="Company"),)),
    }
    result = DocTypeDiscovery(FakeProvider(infos)).discover(["Company"])
    assert ("Company", "Cost Center") in result.plan.cyclic_groups


def test_missing_root_is_actionable():
    with pytest.raises(ValueError, match="Unknown DocType"):
        DocTypeDiscovery(FakeProvider({})).discover(["Sales Order"])


def test_field_generator_is_deterministic_and_reports_unsupported():
    generator = FieldGeneratorRegistry()
    ctx1 = GenerationContext(random.Random(7), industry="food_processing", scenario="production")
    ctx2 = GenerationContext(random.Random(7), industry="food_processing", scenario="production")
    field = FieldInfo("posting_date", "Date")
    assert generator.generate(field, ctx1) == generator.generate(field, ctx2)
    unsupported = generator.generate(FieldInfo("reference", "Dynamic Link"), ctx1)
    assert not unsupported.supported
    assert "controlling" in unsupported.reason
