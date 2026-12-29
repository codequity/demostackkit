"""Tests for metadata-driven DocType discovery and dependency planning."""

from __future__ import annotations

import random
from dataclasses import dataclass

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
        "Sales Order": DocTypeInfo(
            "Sales Order",
            fields=(
                FieldInfo("customer", "Link", options="Customer", required=True),
                FieldInfo("items", "Table", options="Sales Order Item"),
            ),
        ),
        "Customer": DocTypeInfo(
            "Customer", fields=(FieldInfo("territory", "Link", options="Territory"),)
        ),
        "Territory": DocTypeInfo("Territory"),
        "Sales Order Item": DocTypeInfo(
            "Sales Order Item",
            istable=True,
            fields=(FieldInfo("item_code", "Link", options="Item", required=True),),
        ),
        "Item": DocTypeInfo("Item"),
    }
    result = DocTypeDiscovery(FakeProvider(infos)).discover(["Sales Order"])
    assert set(result.plan.doctypes) == set(infos)
    assert result.plan.doctypes.index("Territory") < result.plan.doctypes.index("Customer")
    assert result.plan.doctypes.index("Customer") < result.plan.doctypes.index("Sales Order")
    assert result.categories["Sales Order Item"] == DocTypeCategory.CHILD_TABLE


def test_cycles_are_grouped_instead_of_dropped():
    infos = {
        "Company": DocTypeInfo(
            "Company", fields=(FieldInfo("cost_center", "Link", options="Cost Center"),)
        ),
        "Cost Center": DocTypeInfo(
            "Cost Center", fields=(FieldInfo("company", "Link", options="Company"),)
        ),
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


def test_classifier_covers_all_categories_and_custom_rules():
    classifier = DocTypeClassifier()
    assert classifier.classify(DocTypeInfo("Child", istable=True)) == DocTypeCategory.CHILD_TABLE
    assert classifier.classify(DocTypeInfo("Settings", issingle=True)) == DocTypeCategory.SINGLE
    assert classifier.classify(DocTypeInfo("Virtual", is_virtual=True)) == DocTypeCategory.VIRTUAL
    assert classifier.classify(DocTypeInfo("Activity Log")) == DocTypeCategory.SYSTEM
    assert classifier.classify(DocTypeInfo("Custom Log")) == DocTypeCategory.SYSTEM
    assert classifier.classify(DocTypeInfo("Country")) == DocTypeCategory.REFERENCE
    assert classifier.classify(DocTypeInfo("Stock Settings")) == DocTypeCategory.CONFIGURATION
    assert (
        classifier.classify(DocTypeInfo("Sales Invoice", is_submittable=True))
        == DocTypeCategory.TRANSACTION
    )
    assert classifier.classify(DocTypeInfo("Customer Group")) == DocTypeCategory.MASTER
    assert classifier.classify(DocTypeInfo("Unmapped Thing")) == DocTypeCategory.UNKNOWN
    classifier.register(lambda info: False, DocTypeCategory.UNKNOWN)
    classifier.register(lambda info: info.name.startswith("X"), DocTypeCategory.MASTER)
    assert classifier.classify(DocTypeInfo("X Custom")) == DocTypeCategory.MASTER


def test_dependency_resolver_handles_fetch_from_dynamic_and_missing_targets():
    infos = {
        "Source": DocTypeInfo(
            "Source",
            fields=(
                FieldInfo("party", "Link", options="Customer", required=True),
                FieldInfo("party_name", "Data", fetch_from="party.customer_name"),
                FieldInfo("other_name", "Data", fetch_from="missing.name"),
                FieldInfo("bad_fetch", "Data", fetch_from="party_name.label"),
                FieldInfo("dynamic", "Dynamic Link", options="party_type"),
                FieldInfo("empty_link", "Link"),
                FieldInfo("missing_target", "Link", options="Not Installed"),
                FieldInfo("empty_table", "Table"),
                FieldInfo("rows", "Table MultiSelect", options="Source Row"),
            ),
        ),
        "Customer": DocTypeInfo(
            "Customer", fields=(FieldInfo("source", "Link", options="Source"),)
        ),
        "Source Row": DocTypeInfo("Source Row", istable=True),
    }
    resolver = DependencyResolver(FakeProvider(infos))
    direct = resolver.direct("Source")
    assert {edge.kind for edge in direct} == {
        "link",
        "fetch_from",
        "dynamic_link",
        "table multiselect",
    }
    recursive = resolver.recursive(["Source", "Source"], include_child_tables=False)
    assert all(not edge.child for edge in recursive)
    assert any(edge.target == "Customer" for edge in recursive)


def test_metadata_provider_invalidate_all_and_missing_optional_metadata():
    class Meta:
        fields = None
        module = None
        istable = 0
        issingle = 0
        is_submittable = 0
        is_tree = 0
        is_virtual = 0
        autoname = None

    class Frappe:
        calls = 0

        def get_all(self, doctype, pluck=None):
            return ["A", "A"]

        def get_meta(self, doctype):
            self.calls += 1
            return Meta()

    frappe = Frappe()
    provider = FrappeMetadataProvider(frappe)
    assert provider.list_doctypes() == ["A"]
    assert provider.get_doctype("A").fields == ()
    provider.invalidate()
    provider.get_doctype("A")
    assert frappe.calls == 2


def test_field_generator_supported_and_unsupported_types():
    from datetime import date, datetime, time

    from demostackkit.seeder.dynamic.field_generator import GenerationResult

    registry = FieldGeneratorRegistry()
    context = GenerationContext(random.Random(12), industry="food_processing", scenario="batch_run")
    assert registry.generate(FieldInfo("name", "Data", default="preset"), context).value == "preset"
    assert registry.generate(FieldInfo("active", "Check"), context).value == 0
    assert registry.generate(
        FieldInfo("state", "Select", options="Open\nClosed"), context
    ).value in {"Open", "Closed"}
    assert not registry.generate(FieldInfo("state", "Select"), context).supported
    assert isinstance(registry.generate(FieldInfo("count", "Int"), context).value, int)
    assert isinstance(registry.generate(FieldInfo("amount", "Float"), context).value, float)
    assert isinstance(registry.generate(FieldInfo("day", "Date"), context).value, date)
    assert isinstance(registry.generate(FieldInfo("when", "Datetime"), context).value, datetime)
    assert isinstance(registry.generate(FieldInfo("at", "Time"), context).value, time)
    assert not registry.generate(FieldInfo("link", "Link", options="Customer"), context).supported
    context.link_resolver = lambda doctype, info: "C-1"
    assert registry.generate(FieldInfo("link", "Link", options="Customer"), context).value == "C-1"
    context.link_resolver = lambda doctype, info: None
    assert not registry.generate(FieldInfo("link", "Link", options="Customer"), context).supported
    assert not registry.generate(FieldInfo("ref", "Dynamic Link"), context).supported
    assert (
        "Demo Description"
        in registry.generate(
            FieldInfo("description", "Long Text", label="Description"), context
        ).value
    )
    assert not registry.generate(FieldInfo("rows", "Table", options="Child"), context).supported
    assert not registry.generate(FieldInfo("layout", "HTML"), context).supported
    assert not registry.generate(FieldInfo("unknown", "Mystery"), context).supported
    registry.register("Mystery", lambda info, ctx: GenerationResult("plugin-value"))
    assert registry.generate(FieldInfo("unknown", "Mystery"), context).value == "plugin-value"


def test_discovery_empty_roots_and_custom_classifier():
    provider = FakeProvider({"X Doc": DocTypeInfo("X Doc")})
    discovery = DocTypeDiscovery(provider)
    with pytest.raises(ValueError, match="At least one root"):
        discovery.discover([])
    classifier = DocTypeClassifier()
    classifier.register(lambda info: True, DocTypeCategory.MASTER)
    result = DocTypeDiscovery(provider, classifier).discover(["X Doc"])
    assert result.categories["X Doc"] == DocTypeCategory.MASTER


def test_metadata_provider_skips_fields_without_fieldname():
    from types import SimpleNamespace

    class Meta:
        fields = [
            SimpleNamespace(fieldtype="Data"),
            SimpleNamespace(fieldname="title", fieldtype="Data"),
        ]

    class Frappe:
        def get_meta(self, doctype):
            return Meta()

    info = FrappeMetadataProvider(Frappe()).get_doctype("Custom")
    assert [field.fieldname for field in info.fields] == ["title"]


def test_classifier_exhausts_rules_when_none_match():
    classifier = DocTypeClassifier()
    classifier.register(lambda info: False, DocTypeCategory.MASTER)
    assert classifier.classify(DocTypeInfo("No Rule Match")) == DocTypeCategory.UNKNOWN
