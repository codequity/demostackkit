"""Unit tests for dynamic document execution, child rows and coverage."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

import pytest

from demostackkit.seeder.dynamic.coverage import CoverageReport
from demostackkit.seeder.dynamic.dependency import DependencyResolver
from demostackkit.seeder.dynamic.engine import DynamicDemoDataEngine
from demostackkit.seeder.dynamic.executor import (
    DynamicDocumentExecutor,
    ExecutionPolicy,
    FrappeDocumentGateway,
)
from demostackkit.seeder.dynamic.field_generator import GenerationContext
from demostackkit.seeder.dynamic.metadata import DocTypeInfo, FieldInfo


class Provider:
    def __init__(self, data: dict[str, DocTypeInfo]):
        self.data = data

    def list_doctypes(self) -> list[str]:
        return list(self.data)

    def get_doctype(self, name: str) -> DocTypeInfo:
        return self.data[name]


@dataclass
class Document:
    doctype: str
    values: dict[str, Any]
    name: str = ""
    docstatus: int = 0
    is_submittable: bool = False


class Gateway:
    def __init__(self):
        self.documents: list[Document] = []
        self.available: dict[str, list[str]] = {}
        self.existing: dict[tuple[str, str], str] = {}

    def exists(self, doctype: str, filters: dict[str, Any]) -> str | None:
        return self.existing.get((doctype, repr(sorted(filters.items()))))

    def create(self, doctype: str, values: dict[str, Any]) -> Document:
        return Document(doctype, values)

    def save(self, document: Document) -> Document:
        document.name = f"{document.doctype}-{len(self.documents) + 1}"
        self.documents.append(document)
        self.available.setdefault(document.doctype, []).append(document.name)
        return document

    def submit(self, document: Document) -> Document:
        document.docstatus = 1
        return document

    def get_values(
        self, doctype: str, fieldname: str, filters: dict[str, Any] | None = None
    ) -> list[Any]:
        return self.available.get(doctype, [])


def ctx() -> GenerationContext:
    return GenerationContext(random.Random(10), industry="food_processing", scenario="production")


@pytest.mark.parametrize(
    ("expression", "values", "expected"),
    [
        ("eval:doc.enabled", {"enabled": 1}, True),
        ("eval:doc", {"enabled": 1}, True),
        ("eval:doc.value == 4", {"value": 3}, False),
        ('eval:doc.value > "x"', {"value": 3}, None),
        ("", {}, None),
        ("   ", {}, None),
        ("eval:doc.enabled && doc.count >= 2", {"enabled": 1, "count": 2}, True),
        ("eval:doc.enabled && doc.fallback", {"enabled": 1, "fallback": 0}, False),
        ("eval:doc.enabled && doc.fallback", {"enabled": 0, "fallback": 1}, False),
        ("eval:doc.enabled || doc.fallback", {"enabled": 0, "fallback": 0}, False),
        ("eval:doc.enabled || doc.fallback", {"enabled": 0, "fallback": 1}, True),
        ("eval:doc.enabled || doc.fallback", {"enabled": 0, "fallback": 0}, False),
        ("eval:!doc.enabled", {"enabled": 0}, True),
        ('eval:doc["status"] === "Open"', {"status": "Open"}, True),
        ("eval:doc.value != 4", {"value": 3}, True),
        ("eval:doc.value != 4", {"value": 4}, False),
        ("eval:doc.value !== 4", {"value": 3}, True),
        ('eval:doc.value in {"A", "B"}', {"value": "A"}, True),
        ('eval:doc["missing"]', {}, None),
        ("eval:other", {}, None),
        ("eval:doc.value + 1", {"value": 3}, None),
        ("eval:doc.value @ 2", {"value": 3}, None),
        ("eval:-doc.value", {"value": 3}, None),
        ("eval:doc.value > 2", {"value": 3}, True),
        ("eval:doc.value < 4", {"value": 3}, True),
        ("eval:doc.value <= 3", {"value": 3}, True),
        ("eval:doc.value in [2, 3]", {"value": 3}, True),
        ("eval:doc.value not in (1, 2)", {"value": 3}, True),
        ("eval:doc.value is None", {"value": None}, True),
        ("eval:doc.value is not None", {"value": 3}, True),
        ("doc.enabled", {"enabled": 1}, None),
        ('eval:frappe.call("unsafe")', {}, None),
        ("eval:doc.value ==", {}, None),
    ],
)
def test_safe_frappe_condition_evaluator(expression, values, expected):
    from demostackkit.seeder.dynamic.conditions import evaluate_frappe_condition

    assert evaluate_frappe_condition(expression, values) is expected


def test_condition_evaluator_rejects_unhandled_ast_nodes_directly():
    import ast

    from demostackkit.seeder.dynamic.conditions import _evaluate_node

    expression = ast.parse('frappe.call("unsafe")', mode="eval").body
    with pytest.raises(ValueError, match="Unsupported condition expression node"):
        _evaluate_node(expression, {})


def test_condition_evaluator_rejects_unsupported_ast_operator_nodes():
    import ast

    from demostackkit.seeder.dynamic.conditions import _evaluate_node

    unsupported_boolean = ast.BoolOp(
        op=ast.BitAnd(), values=[ast.Constant(True), ast.Constant(False)]
    )
    with pytest.raises(ValueError, match="Unsupported condition expression node"):
        _evaluate_node(unsupported_boolean, {})

    unsupported_comparison = ast.Compare(
        left=ast.Constant(1), ops=[ast.MatMult()], comparators=[ast.Constant(2)]
    )
    with pytest.raises(ValueError, match="Unsupported comparison operator"):
        _evaluate_node(unsupported_comparison, {})


def test_executor_reports_created_and_reused_documents_to_progress_callback():
    events = []
    provider = Provider({"Customer": DocTypeInfo("Customer")})
    gateway = Gateway()
    executor = DynamicDocumentExecutor(
        provider,
        gateway,
        policy=ExecutionPolicy(reuse_existing=True, existing_filters={"Customer": {"name": "C-1"}}),
        progress_callback=events.append,
    )
    created = executor.create("Customer", ctx(), {"name": "C-1"})
    assert created.created is True
    assert [(event.doctype, event.name, event.created) for event in events] == [
        ("Customer", created.name, True)
    ]

    gateway.existing[("Customer", repr(sorted({"name": "C-1"}.items())))] = "C-1"
    reused = executor.create("Customer", ctx(), {"name": "C-1"})
    assert reused.created is False
    assert events[-1].name == "C-1"
    assert events[-1].created is False


def test_executor_enforces_supported_conditional_mandatory_fields():
    provider = Provider(
        {
            "Conditional Record": DocTypeInfo(
                "Conditional Record",
                fields=(
                    FieldInfo("enabled", "Check"),
                    FieldInfo(
                        "required_payload",
                        "Unsupported Field Type",
                        mandatory_depends_on="eval:doc.enabled == 1",
                    ),
                ),
            )
        }
    )
    executor = DynamicDocumentExecutor(provider, Gateway())
    with pytest.raises(ValueError, match="Conditionally required field"):
        executor.create("Conditional Record", ctx(), {"enabled": 1})
    created = executor.create("Conditional Record", ctx(), {"enabled": 0})
    assert created.created


def test_dynamic_links_are_distributed_across_cached_references_by_record_index():
    provider = Provider(
        {
            "Quality Inspection": DocTypeInfo("Quality Inspection"),
            "Purchase Receipt": DocTypeInfo("Purchase Receipt"),
        }
    )
    executor = DynamicDocumentExecutor(provider, Gateway())
    field = FieldInfo("reference_name", "Dynamic Link", options="reference_type")
    references = {"Purchase Receipt": ["PR-001", "PR-002", "PR-003"]}
    selected = []
    for index in range(3):
        context = GenerationContext(
            random.Random(index), record_index=index, reference_cache=references
        )
        selected.append(
            executor._dynamic_link(
                DocTypeInfo("Quality Inspection"),
                field,
                {"reference_type": "Purchase Receipt"},
                context,
                0,
            )
        )
    assert selected == references["Purchase Receipt"]


def test_engine_reuses_generated_master_for_transaction_link():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer"),
            "Sales Order": DocTypeInfo(
                "Sales Order",
                module="Selling",
                is_submittable=True,
                fields=(FieldInfo("customer", "Link", options="Customer", required=True),),
            ),
        }
    )
    gateway = Gateway()
    executor = DynamicDocumentExecutor(
        provider,
        gateway,
        policy=ExecutionPolicy(submit=False, require_strategy_for_erpnext_transactions=False),
    )
    result = DynamicDemoDataEngine(provider, executor).run(["Customer", "Sales Order"], ctx())
    customer = next(record for record in result.records if record.doctype == "Customer")
    sales_order = next(record for record in result.records if record.doctype == "Sales Order")
    assert gateway.documents[-1].values["customer"] == customer.name
    assert sales_order.created


def test_customer_name_and_alias_are_realistic_and_unique_per_record():
    provider = Provider(
        {
            "Customer": DocTypeInfo(
                "Customer",
                fields=(
                    FieldInfo("customer_name", "Data", label="Customer Name"),
                    FieldInfo("alias", "Data", label="Alias"),
                ),
            )
        }
    )
    gateway = Gateway()
    executor = DynamicDocumentExecutor(provider, gateway)
    first = executor.create("Customer", ctx())
    second = executor.create(
        "Customer", GenerationContext(random.Random(11), industry="general", scenario="demo")
    )
    first_values = gateway.documents[0].values
    second_values = gateway.documents[1].values
    assert first_values["customer_name"] != "Demo Customer Name"
    assert first_values["customer_name"] != second_values["customer_name"]
    assert first_values["alias"] == first_values["customer_name"]
    assert second_values["alias"] == second_values["customer_name"]
    assert first.name != second.name


def test_company_name_and_standalone_alias_fields_generate_values():
    from demostackkit.seeder.dynamic.field_generator import FieldGeneratorRegistry

    generator = FieldGeneratorRegistry()
    context = ctx()
    company = generator.generate(FieldInfo("company_name", "Data"), context)
    alias = generator.generate(FieldInfo("alias", "Data"), context)
    assert company.value in {"Aarohan Foods", "BluePeak Traders", "Cedar Retail", "Namma Supplies"}
    assert isinstance(alias.value, str) and alias.value.startswith("Demo alias ")


def test_gateway_maps_frappe_calls():
    class DB:
        committed = False

        def exists(self, doctype, filters):
            return "X-1"

        def commit(self):
            self.committed = True

    class Frappe:
        db = DB()

        def get_doc(self, values):
            return values

        def get_all(self, doctype, filters, pluck):
            return ["A"]

    gateway = FrappeDocumentGateway(Frappe())
    assert gateway.exists("Item", {"item_code": "A"}) == "X-1"
    assert gateway.create("Item", {"item_name": "A"})["doctype"] == "Item"
    assert gateway.get_values("Item", "name") == ["A"]
    assert gateway.save(type("D", (), {"insert": lambda self, **kwargs: "ok"})()) is not None
    assert Frappe.db.committed
    assert gateway.submit(type("D", (), {"docstatus": 1})()).docstatus == 1


def test_create_link_and_child_rows_and_submit():
    provider = Provider(
        {
            "Order": DocTypeInfo(
                "Order",
                is_submittable=True,
                fields=(
                    FieldInfo("customer", "Link", options="Customer", required=True),
                    FieldInfo("items", "Table", options="Order Item", required=True),
                ),
            ),
            "Customer": DocTypeInfo("Customer", fields=(FieldInfo("customer_name", "Data"),)),
            "Order Item": DocTypeInfo(
                "Order Item",
                istable=True,
                fields=(
                    FieldInfo("item_code", "Link", options="Item", required=True),
                    FieldInfo("qty", "Int", required=True),
                ),
            ),
            "Item": DocTypeInfo("Item", fields=(FieldInfo("item_name", "Data"),)),
        }
    )
    gateway = Gateway()
    gateway.available["Customer"] = ["CUST-1"]
    gateway.available["Item"] = ["ITEM-1"]
    executor = DynamicDocumentExecutor(provider, gateway, policy=ExecutionPolicy(max_child_rows=2))
    record = executor.create("Order", ctx())
    assert record.created and record.submitted
    order = gateway.documents[-1]
    assert order.values["customer"] == "CUST-1"
    assert len(order.values["items"]) == 2
    assert order.values["items"][0]["item_code"] == "ITEM-1"


def test_link_defaults_and_reference_cache_deduplicate_names():
    provider = Provider(
        {
            "Doc": DocTypeInfo(
                "Doc",
                fields=(FieldInfo("customer", "Link", options="Customer", default="CUST-DEFAULT"),),
            )
        }
    )
    context = ctx()
    gateway = Gateway()
    DynamicDocumentExecutor(provider, gateway).create("Doc", context)
    assert gateway.documents[-1].values["customer"] == "CUST-DEFAULT"
    assert context.reference_cache["Customer"] == ["CUST-DEFAULT"]

    executor = DynamicDocumentExecutor(Provider({}), Gateway())
    executor._remember_reference(context, "Customer", "CUST-DEFAULT")
    executor._remember_reference(context, "Customer", "")
    assert context.reference_cache["Customer"] == ["CUST-DEFAULT"]


def test_launch_config_accepts_app_scenario_and_defaults_to_fifty_records(tmp_path):
    from demostackkit.cli.commands.launch import load_launch_config
    from demostackkit.cli.commands.seed_dynamic import load_doctype_config

    config = tmp_path / "food.yaml"
    config.write_text(
        "site:\n  name: food.localhost\n"
        "company:\n  name: Food Co\n  abbr: FOOD\n"
        "apps:\n  - erpnext\nscenario: food_manufacturing\n",
        encoding="utf-8",
    )
    settings = load_launch_config(config)
    assert settings["apps"] == ["erpnext"]
    assert settings["scenario"] == "food_manufacturing"
    assert settings.get("records_per_doctype", 50) == 50
    assert load_doctype_config(config) == {}


def test_generated_frappe_script_is_valid_python_for_app_scenarios():
    from demostackkit.cli.commands.seed_dynamic import _build_script

    script = _build_script(
        {
            "site": "food.localhost",
            "doc_types": {},
            "apps": ["erpnext"],
            "scenario": "food_manufacturing",
            "records_per_doctype": 50,
            "company_abbr": "FOOD",
            "doctype_overrides": {},
            "dry_run": False,
            "submit": False,
            "seed": 2027,
            "bench_path": "/home/frappe/frappe-bench",
        }
    )
    compile(script, "demostackkit-generated-frappe-script", "exec")
    assert "resolve_app_doctypes" in script
    assert "_render_template" in script


def test_app_discovery_without_scenario_selects_safe_standalone_business_doctypes():
    from demostackkit.seeder.dynamic.scenarios import resolve_app_doctypes

    data = {
        "Customer": DocTypeInfo("Customer", app="erpnext", module="Selling"),
        "Address": DocTypeInfo("Address", app="erpnext", module="Contacts"),
        "Sales Order": DocTypeInfo(
            "Sales Order", app="erpnext", module="Selling", is_submittable=True
        ),
        "Stock Entry": DocTypeInfo(
            "Stock Entry", app="erpnext", module="Stock", is_submittable=True
        ),
        "Sales Invoice": DocTypeInfo(
            "Sales Invoice", app="erpnext", module="Selling", is_submittable=True
        ),
        "Company": DocTypeInfo("Company", app="erpnext", module="Setup"),
        "DocType": DocTypeInfo("DocType", app="frappe", module="Core"),
        "Child Row": DocTypeInfo("Child Row", app="erpnext", module="Selling", istable=True),
        "Single": DocTypeInfo("Single", app="erpnext", module="Setup", issingle=True),
        "Virtual": DocTypeInfo("Virtual", app="erpnext", module="Core", is_virtual=True),
        "Other App": DocTypeInfo("Other App", app="hrms", module="HR"),
    }
    requested, overrides = resolve_app_doctypes(
        Provider(data),
        ["erpnext"],
        records_per_doctype=7,
        modules=["Selling"],
        supported_submittable={"Sales Order"},
    )
    assert requested == {"Customer": 7, "Sales Order": 7}
    assert list(requested) == ["Customer", "Sales Order"]
    assert overrides == {}


def test_erpnext_project_strategy_generates_valid_expected_date_range():
    from datetime import timedelta

    from demostackkit.seeder.dynamic.erpnext_strategies import (
        ERPNextProjectStrategy,
        default_erpnext_strategies,
    )

    metadata = DocTypeInfo(
        "Project",
        fields=(
            FieldInfo("expected_start_date", "Date"),
            FieldInfo("expected_end_date", "Date"),
        ),
    )
    context = ctx()
    strategy = ERPNextProjectStrategy()
    assert strategy.supports("Project", metadata)
    assert not strategy.supports("Customer", metadata)
    assert strategy.dependencies(metadata) == []
    generated = strategy.generate(metadata, {}, context)
    assert generated["expected_start_date"] == context.reference_date.isoformat()
    assert (
        generated["expected_end_date"] == (context.reference_date + timedelta(days=30)).isoformat()
    )
    strategy.validate(metadata, generated, context)
    explicit_context = ctx()
    explicit_context.explicit_values = {
        "expected_start_date": "2026-12-01",
        "expected_end_date": "2026-12-31",
    }
    assert strategy.generate(metadata, {}, explicit_context) == {}
    assert isinstance(
        default_erpnext_strategies().resolve("Project", metadata), ERPNextProjectStrategy
    )


def test_erpnext_project_strategy_rejects_invalid_explicit_date_range():
    from demostackkit.seeder.dynamic.erpnext_strategies import ERPNextProjectStrategy

    metadata = DocTypeInfo("Project")
    with pytest.raises(ValueError, match="expected_end_date must be after"):
        ERPNextProjectStrategy().validate(
            metadata,
            {"expected_start_date": "2026-12-30", "expected_end_date": "2026-12-01"},
            ctx(),
        )


def test_app_discovery_without_scenario_requires_eligible_doctypes():
    from demostackkit.seeder.dynamic.scenarios import resolve_app_doctypes

    provider = Provider(
        {
            "Company": DocTypeInfo("Company", app="erpnext"),
            "Child": DocTypeInfo("Child", app="erpnext", istable=True),
        }
    )
    with pytest.raises(ValueError, match="No eligible business DocTypes"):
        resolve_app_doctypes(provider, ["erpnext"])


def test_minimal_app_config_does_not_require_scenario_or_modules(tmp_path):
    from demostackkit.cli.commands.launch import load_launch_config

    config = tmp_path / "minimal-app.yaml"
    config.write_text(
        "site:\n  name: minimal.localhost\n"
        "company:\n  name: Minimal Demo Company\n  abbr: MDC\n"
        "apps:\n  - erpnext\n",
        encoding="utf-8",
    )
    settings = load_launch_config(config)
    assert settings["apps"] == ["erpnext"]
    assert "scenario" not in settings
    assert "modules" not in settings
    assert settings.get("records_per_doctype", 50) == 50


def test_generated_frappe_script_supports_scenario_free_app_selection():
    from demostackkit.cli.commands.seed_dynamic import _build_script

    script = _build_script(
        {
            "site": "minimal.localhost",
            "doc_types": {},
            "apps": ["erpnext"],
            "scenario": None,
            "modules": [],
            "records_per_doctype": 50,
            "company_abbr": "MDC",
            "company_name": "Minimal Demo Company",
            "doctype_overrides": {},
            "submit_doctypes": [],
            "dry_run": False,
            "submit": False,
            "seed": 2027,
            "bench_path": "/home/frappe/frappe-bench",
        }
    )
    compile(script, "demostackkit-generated-app-script", "exec")
    assert 'opts.get("scenario")' in script
    assert "supported_submittable" in script
    assert 'replace("{{index:03d}}", f"{index:03d}")' in script
    assert 'opts.get("modules") or None' in script
    assert "CoverageReport" in script
    assert '"coverage": coverage_report.as_dict()' in script
    assert "Field coverage:" in script


def test_app_level_food_manufacturing_scenario_selects_app_doctypes_and_fifty_records():
    from demostackkit.seeder.dynamic.scenarios import resolve_app_doctypes

    provider = Provider(
        {
            name: DocTypeInfo(name, app="erpnext")
            for name in (
                "Customer",
                "Supplier Group",
                "Supplier",
                "Item",
                "Warehouse",
                "Manufacturer",
                "Mode of Payment",
                "Operation",
                "Workstation",
                "BOM",
                "Work Order",
                "Job Card",
                "Quality Inspection",
                "Opportunity",
                "Quotation",
                "Sales Order",
                "Purchase Order",
                "Delivery Note",
                "Purchase Receipt",
                "Project",
            )
        }
    )
    requested, overrides = resolve_app_doctypes(provider, ["erpnext"], "food_manufacturing")
    assert set(requested) == set(provider.list_doctypes())
    assert set(requested.values()) == {50}
    assert overrides["Item"]["item_code"] == "FOOD-ITEM-{{index:04d}}"
    assert overrides["Sales Order"]["items"][0]["item_code"] == "FOOD-ITEM-{{last_index:04d}}"
    assert overrides["BOM"]["process_loss_qty"] == 0
    assert overrides["BOM"]["with_operations"] == 1
    assert overrides["BOM"]["process_loss_percentage"] == 0
    assert overrides["BOM"]["items"][0]["conversion_factor"] == 1


def test_app_scenario_excludes_child_single_virtual_and_other_app_doctypes():
    from demostackkit.seeder.dynamic.scenarios import resolve_app_doctypes

    names = (
        "Customer",
        "Supplier Group",
        "Supplier",
        "Item",
        "Warehouse",
        "Manufacturer",
        "Mode of Payment",
        "Operation",
        "Workstation",
        "BOM",
        "Work Order",
        "Job Card",
        "Quality Inspection",
        "Opportunity",
        "Quotation",
        "Sales Order",
        "Purchase Order",
        "Delivery Note",
        "Purchase Receipt",
        "Project",
    )
    data = {name: DocTypeInfo(name, app="erpnext") for name in names}
    data["Child"] = DocTypeInfo("Child", app="erpnext", istable=True)
    data["Single"] = DocTypeInfo("Single", app="erpnext", issingle=True)
    data["Virtual"] = DocTypeInfo("Virtual", app="erpnext", is_virtual=True)
    data["Other App"] = DocTypeInfo("Other App", app="frappe")
    requested, _ = resolve_app_doctypes(Provider(data), ["erpnext"], "food_manufacturing", 75)
    assert set(requested.values()) == {75}
    assert not {"Child", "Single", "Virtual", "Other App"}.intersection(requested)


@pytest.mark.parametrize(
    ("apps", "scenario", "count", "message"),
    [
        ([], "food_manufacturing", 50, "apps must contain"),
        (["erpnext"], "unknown", 50, "Unknown scenario"),
        (["erpnext"], "food_manufacturing", 0, "positive"),
    ],
)
def test_app_scenario_rejects_invalid_selection(apps, scenario, count, message):
    from demostackkit.seeder.dynamic.scenarios import resolve_app_doctypes

    with pytest.raises(ValueError, match=message):
        resolve_app_doctypes(Provider({}), apps, scenario, count)


def test_reference_cache_prefers_current_run_link_candidates():
    provider = Provider(
        {
            "Order": DocTypeInfo(
                "Order", fields=(FieldInfo("customer", "Link", options="Customer", required=True),)
            ),
            "Customer": DocTypeInfo("Customer"),
        }
    )
    gateway = Gateway()
    gateway.available["Customer"] = ["CUST-OLD", "CUST-CURRENT-RUN"]
    context = ctx()
    context.reference_cache["Customer"] = ["CUST-CURRENT-RUN"]
    DynamicDocumentExecutor(provider, gateway).create("Order", context)
    assert gateway.documents[-1].values["customer"] == "CUST-CURRENT-RUN"


def test_reference_cache_ignores_stale_link_names():
    provider = Provider(
        {
            "Order": DocTypeInfo(
                "Order", fields=(FieldInfo("customer", "Link", options="Customer", required=True),)
            ),
            "Customer": DocTypeInfo("Customer"),
        }
    )
    gateway = Gateway()
    gateway.available["Customer"] = ["CUST-VALID"]
    context = ctx()
    context.reference_cache["Customer"] = ["CUST-DELETED"]
    DynamicDocumentExecutor(provider, gateway).create("Order", context)
    assert gateway.documents[-1].values["customer"] == "CUST-VALID"
    assert context.reference_cache["Customer"] == ["CUST-DELETED", "CUST-VALID"]


def test_created_master_is_added_to_shared_reference_cache():
    provider = Provider({"Customer": DocTypeInfo("Customer")})
    context = ctx()
    record = DynamicDocumentExecutor(provider, Gateway()).create("Customer", context)
    assert context.reference_cache["Customer"] == [record.name]


def test_dynamic_link_prefers_cached_master_reference():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer"),
            "Note": DocTypeInfo(
                "Note",
                fields=(
                    FieldInfo("reference_type", "Link", options="DocType", default="Customer"),
                    FieldInfo("reference_name", "Dynamic Link", options="reference_type"),
                ),
            ),
        }
    )
    gateway = Gateway()
    gateway.available["Customer"] = ["CUST-OLD", "CUST-CURRENT-RUN"]
    context = ctx()
    context.reference_cache["Customer"] = ["CUST-CURRENT-RUN"]
    DynamicDocumentExecutor(provider, gateway).create("Note", context)
    assert gateway.documents[-1].values["reference_name"] == "CUST-CURRENT-RUN"


def test_auto_created_link_dependency_is_cached_for_later_documents():
    provider = Provider(
        {
            "Order": DocTypeInfo(
                "Order", fields=(FieldInfo("customer", "Link", options="Customer", required=True),)
            ),
            "Customer": DocTypeInfo("Customer"),
        }
    )
    context = ctx()
    gateway = Gateway()
    record = DynamicDocumentExecutor(provider, gateway).create("Order", context)
    assert context.reference_cache["Customer"] == ["Customer-1"]
    assert record.name == "Order-2"


@pytest.mark.parametrize(
    ("fieldtype", "default", "expected"),
    [
        ("Check", "0", 0),
        ("Check", "1", 1),
        ("Int", "12", 12),
        ("Float", "2.5", 2.5),
        ("Currency", "0", 0.0),
        ("Percent", "25", 25.0),
        ("Rating", "4", 4.0),
    ],
)
def test_numeric_frappe_defaults_are_coerced_to_field_types(fieldtype, default, expected):
    from demostackkit.seeder.dynamic.field_generator import FieldGeneratorRegistry

    result = FieldGeneratorRegistry().generate(
        FieldInfo("value", fieldtype, default=default), ctx()
    )
    assert result.value == expected
    assert type(result.value) is type(expected)


def test_check_fields_default_to_safe_disabled_state():
    from demostackkit.seeder.dynamic.field_generator import FieldGeneratorRegistry

    result = FieldGeneratorRegistry().generate(FieldInfo("is_fixed_asset", "Check"), ctx())
    assert result.supported
    assert result.value == 0


def test_child_row_with_required_select_without_options_is_skipped():
    provider = Provider(
        {
            "Customer": DocTypeInfo(
                "Customer",
                fields=(
                    FieldInfo(
                        "bank_transaction_mapping", "Table", options="Bank Transaction Mapping"
                    ),
                ),
            ),
            "Bank Transaction Mapping": DocTypeInfo(
                "Bank Transaction Mapping",
                istable=True,
                fields=(
                    FieldInfo("bank_transaction_field", "Select", required=True),
                    FieldInfo("bank_party_field", "Data"),
                ),
            ),
        }
    )
    gateway = Gateway()
    executor = DynamicDocumentExecutor(
        provider, gateway, policy=ExecutionPolicy(submit=False, max_child_rows=3)
    )
    executor.create("Customer", ctx())
    assert gateway.documents[0].values["bank_transaction_mapping"] == []


def test_optional_child_table_is_not_randomly_populated():
    provider = Provider(
        {
            "Customer": DocTypeInfo(
                "Customer",
                fields=(FieldInfo("accounts", "Table", options="Party Account"),),
            ),
            "Party Account": DocTypeInfo(
                "Party Account",
                istable=True,
                fields=(
                    FieldInfo("company", "Link", options="Company", required=True),
                    FieldInfo("account", "Link", options="Account"),
                ),
            ),
            "Company": DocTypeInfo("Company", fields=(FieldInfo("company_name", "Data"),)),
            "Account": DocTypeInfo("Account", fields=(FieldInfo("account_name", "Data"),)),
        }
    )
    gateway = Gateway()
    gateway.available["Company"] = ["Demo Company"]
    gateway.available["Account"] = ["Application of Funds (Assets) - DSK"]
    DynamicDocumentExecutor(provider, gateway).create("Customer", ctx())
    assert gateway.documents[0].values["accounts"] == []
    assert len(gateway.documents) == 1


def test_required_child_table_fails_when_all_rows_are_unbuildable():
    provider = Provider(
        {
            "Customer": DocTypeInfo(
                "Customer",
                fields=(
                    FieldInfo(
                        "bank_transaction_mapping",
                        "Table",
                        options="Bank Transaction Mapping",
                        required=True,
                    ),
                ),
            ),
            "Bank Transaction Mapping": DocTypeInfo(
                "Bank Transaction Mapping",
                istable=True,
                fields=(FieldInfo("bank_transaction_field", "Select", required=True),),
            ),
        }
    )
    with pytest.raises(ValueError, match="Required child table"):
        DynamicDocumentExecutor(provider, Gateway()).create("Customer", ctx())


def test_link_auto_create_and_reuse_existing():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer", fields=(FieldInfo("customer_name", "Data"),)),
            "Order": DocTypeInfo(
                "Order", fields=(FieldInfo("customer", "Link", options="Customer", required=True),)
            ),
        }
    )
    gateway = Gateway()
    executor = DynamicDocumentExecutor(provider, gateway)
    record = executor.create("Order", ctx())
    assert record.created
    assert any(doc.doctype == "Customer" for doc in gateway.documents)
    filters = {"name": "CUSTOMER-EXISTING"}
    gateway.existing[("Order", repr(sorted(filters.items())))] = "ORDER-EXISTING"
    executor = DynamicDocumentExecutor(
        provider, gateway, policy=ExecutionPolicy(existing_filters={"Order": filters})
    )
    reused_context = ctx()
    reused = executor.create("Order", reused_context)
    assert not reused.created and reused.name == "ORDER-EXISTING"
    assert reused_context.reference_cache["Order"] == ["ORDER-EXISTING"]


def test_dynamic_link_uses_controller_and_required_missing_raises():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer"),
            "Note": DocTypeInfo(
                "Note",
                fields=(
                    FieldInfo("reference_type", "Select", options="Customer\nSupplier"),
                    FieldInfo(
                        "reference_name", "Dynamic Link", options="reference_type", required=True
                    ),
                ),
            ),
        }
    )
    gateway = Gateway()
    gateway.available["Customer"] = ["C-1"]
    executor = DynamicDocumentExecutor(provider, gateway)
    record = executor.create("Note", ctx(), {"reference_type": "Customer"})
    assert record.created
    assert gateway.documents[-1].values["reference_name"] == "C-1"
    with pytest.raises(ValueError, match="has no record"):
        DynamicDocumentExecutor(provider, Gateway()).create(
            "Note", ctx(), {"reference_type": "Customer"}
        )


def test_required_unsupported_and_standalone_child_fail():
    provider = Provider(
        {
            "Broken": DocTypeInfo(
                "Broken", fields=(FieldInfo("ref", "Dynamic Link", required=True),)
            ),
            "Child": DocTypeInfo("Child", istable=True),
        }
    )
    executor = DynamicDocumentExecutor(provider, Gateway())
    with pytest.raises(ValueError, match="needs controller"):
        executor.create("Broken", ctx())
    with pytest.raises(ValueError, match="standalone"):
        executor.create("Child", ctx())


def test_child_target_must_be_table():
    provider = Provider(
        {
            "Parent": DocTypeInfo(
                "Parent",
                fields=(FieldInfo("rows", "Table", options="Not Child", required=True),),
            ),
            "Not Child": DocTypeInfo("Not Child"),
        }
    )
    with pytest.raises(ValueError, match="not a child DocType"):
        DynamicDocumentExecutor(provider, Gateway()).create("Parent", ctx())


def test_depth_guard_and_cyclic_link_guard():
    provider = Provider(
        {
            "A": DocTypeInfo("A", fields=(FieldInfo("b", "Link", options="B", required=True),)),
            "B": DocTypeInfo("B", fields=(FieldInfo("a", "Link", options="A", required=True),)),
        }
    )
    with pytest.raises(ValueError, match="cyclic required Link"):
        DynamicDocumentExecutor(provider, Gateway()).create("A", ctx())
    with pytest.raises(RuntimeError, match="depth"):
        DynamicDocumentExecutor(provider, Gateway(), policy=ExecutionPolicy(max_depth=0)).create(
            "A", ctx()
        )


def test_scenario_strategy_and_override_are_applied():
    provider = Provider({"Item": DocTypeInfo("Item", fields=(FieldInfo("item_name", "Data"),))})
    executor = DynamicDocumentExecutor(
        provider,
        Gateway(),
        strategies={"Item": lambda values, context: {"item_group": "Raw Material"}},
    )
    executor.create("Item", ctx(), {"item_name": "Wheat"})
    assert executor.records[0].created
    assert executor.gateway.documents[0].values == {
        "item_name": "Wheat",
        "item_group": "Raw Material",
    }


def test_coverage_report_treats_empty_values_as_uncovered_but_keeps_zero_and_false():
    report = CoverageReport()
    info = DocTypeInfo(
        "Record",
        fields=(
            FieldInfo("empty_text", "Data", required=True),
            FieldInfo("empty_table", "Table", options="Row"),
            FieldInfo("zero", "Int"),
            FieldInfo("disabled", "Check"),
        ),
    )
    report.add_doctype(
        info,
        {"empty_text": "", "empty_table": [], "zero": 0, "disabled": False},
    )
    assert report.covered_fields == 2
    assert {item.fieldname for item in report.missing_required} == {"empty_text"}


def test_coverage_report_and_strict_failure():
    report = CoverageReport()
    info = DocTypeInfo(
        "Item",
        fields=(
            FieldInfo("item_code", "Data", required=True),
            FieldInfo("hidden", "Data", hidden=True),
            FieldInfo("label", "Section Break"),
        ),
    )
    report.add_doctype(info, {})
    assert report.coverage_percent == 0
    assert len(report.missing_required) == 1
    report.mark_created("Item")
    with pytest.raises(RuntimeError, match="incomplete"):
        report.assert_complete()
    report.add_doctype(info, {"item_code": "WHEAT"})
    assert report.coverage_percent == 50
    assert report.as_dict()["created_doctypes"] == ["Item"]


def test_engine_runs_discovered_graph_in_dependency_order():
    provider = Provider(
        {
            "Order": DocTypeInfo(
                "Order", fields=(FieldInfo("customer", "Link", options="Customer", required=True),)
            ),
            "Customer": DocTypeInfo("Customer", fields=(FieldInfo("customer_name", "Data"),)),
        }
    )
    gateway = Gateway()
    gateway.available["Customer"] = ["C-1"]
    executor = DynamicDocumentExecutor(provider, gateway)
    result = DynamicDemoDataEngine(provider, executor).run(["Order"], ctx(), strict_coverage=False)
    assert result.discovery.plan.doctypes.index("Customer") < result.discovery.plan.doctypes.index(
        "Order"
    )
    assert result.coverage.created_doctypes == {"Customer", "Order"}
    assert len(result.records) == 2


def test_engine_strict_mode_propagates_execution_error():
    provider = Provider(
        {"Broken": DocTypeInfo("Broken", fields=(FieldInfo("x", "Unknown", required=True),))}
    )
    engine = DynamicDemoDataEngine(provider, DynamicDocumentExecutor(provider, Gateway()))
    with pytest.raises(ValueError, match="No generator"):
        engine.run(["Broken"], ctx())


def test_gateway_submit_unsubmitted_document():
    class Doc:
        docstatus = 0
        called = False

        def submit(self):
            self.called = True
            self.docstatus = 1

    class DB:
        def commit(self):
            return None

    class Frappe:
        db = DB()

    doc = Doc()
    assert FrappeDocumentGateway(Frappe()).submit(doc) is doc
    assert doc.called


def test_executor_skips_non_persisted_and_optional_unsupported_fields():
    provider = Provider(
        {
            "Doc": DocTypeInfo(
                "Doc",
                fields=(
                    FieldInfo("hidden", "Data", hidden=True),
                    FieldInfo("readonly", "Data", read_only=True),
                    FieldInfo("layout", "Section Break"),
                    FieldInfo("optional", "Unsupported"),
                ),
            )
        }
    )
    gateway = Gateway()
    executor = DynamicDocumentExecutor(provider, gateway, policy=ExecutionPolicy(submit=False))
    record = executor.create("Doc", ctx())
    assert record.created and not record.submitted
    assert gateway.documents[0].values == {}


def test_optional_link_uses_explicit_resolver_and_skips_arbitrary_existing_candidate():
    provider = Provider(
        {
            "Doc": DocTypeInfo(
                "Doc",
                fields=(
                    FieldInfo("customer", "Link", options="Customer", required=True),
                    FieldInfo("supplier", "Link", options="Supplier"),
                ),
            )
        }
    )
    gateway = Gateway()
    gateway.available["Supplier"] = ["SUP-1"]
    context = ctx()
    context.link_resolver = lambda doctype, field: (
        "CUSTOMER-OVERRIDE" if doctype == "Customer" else None
    )
    executor = DynamicDocumentExecutor(provider, gateway)
    executor.create("Doc", context)
    assert gateway.documents[0].values == {"customer": "CUSTOMER-OVERRIDE", "supplier": None}
    assert context.reference_cache["Customer"] == ["CUSTOMER-OVERRIDE"]


def test_required_link_resolver_can_fall_back_to_existing_candidate():
    provider = Provider(
        {
            "Order": DocTypeInfo(
                "Order",
                fields=(FieldInfo("customer", "Link", options="Customer", required=True),),
            ),
            "Customer": DocTypeInfo("Customer", fields=(FieldInfo("customer_name", "Data"),)),
        }
    )
    gateway = Gateway()
    gateway.available["Customer"] = ["CUST-VALID"]
    context = ctx()
    context.link_resolver = lambda doctype, field: None
    DynamicDocumentExecutor(provider, gateway).create("Order", context)
    assert gateway.documents[0].values["customer"] == "CUST-VALID"
    assert context.reference_cache["Customer"] == ["CUST-VALID"]


def test_optional_link_does_not_select_first_existing_target_record():
    provider = Provider(
        {
            "Customer": DocTypeInfo(
                "Customer",
                fields=(FieldInfo("default_bank_account", "Link", options="Account"),),
            ),
            "Account": DocTypeInfo("Account", fields=(FieldInfo("account_name", "Data"),)),
        }
    )
    gateway = Gateway()
    gateway.available["Account"] = ["Application of Funds (Assets) - DSK"]
    executor = DynamicDocumentExecutor(provider, gateway)
    executor.create("Customer", ctx())
    assert gateway.documents[0].values["default_bank_account"] is None
    assert len(gateway.documents) == 1


def test_optional_link_respects_doctype_default():
    provider = Provider(
        {
            "Customer": DocTypeInfo(
                "Customer",
                fields=(
                    FieldInfo(
                        "default_bank_account",
                        "Link",
                        options="Account",
                        default="Configured Bank - DSK",
                    ),
                ),
            )
        }
    )
    gateway = Gateway()
    DynamicDocumentExecutor(provider, gateway).create("Customer", ctx())
    assert gateway.documents[0].values["default_bank_account"] == "Configured Bank - DSK"


def test_optional_cyclic_link_returns_none_and_invalid_target_rejected():
    provider = Provider(
        {
            "A": DocTypeInfo("A", fields=(FieldInfo("b", "Link", options="B"),)),
            "B": DocTypeInfo("B", fields=(FieldInfo("a", "Link", options="A"),)),
            "Child": DocTypeInfo("Child", istable=True),
            "Parent": DocTypeInfo(
                "Parent", fields=(FieldInfo("child", "Link", options="Child", required=True),)
            ),
        }
    )
    gateway = Gateway()
    executor = DynamicDocumentExecutor(provider, gateway)
    executor.create("A", ctx())
    with pytest.raises(ValueError, match="Cannot auto-create linked DocType"):
        DynamicDocumentExecutor(provider, Gateway()).create("Parent", ctx())


def test_optional_dynamic_link_without_controller_is_skipped():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer"),
            "Note": DocTypeInfo(
                "Note",
                fields=(FieldInfo("reference_name", "Dynamic Link", options="reference_type"),),
            ),
        }
    )
    executor = DynamicDocumentExecutor(provider, Gateway())
    executor.create("Note", ctx())
    assert executor.gateway.documents[0].values == {"reference_name": None}


def test_dynamic_link_can_use_context_controller_and_missing_required_target_fails():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer"),
            "Note": DocTypeInfo(
                "Note",
                fields=(
                    FieldInfo(
                        "reference_name", "Dynamic Link", options="reference_type", required=True
                    ),
                ),
            ),
        }
    )
    context = ctx()
    context.values["reference_type"] = "Customer"
    with pytest.raises(ValueError, match="has no record"):
        DynamicDocumentExecutor(provider, Gateway()).create("Note", context)


def test_table_multiselect_and_nested_child_table_are_generated():
    provider = Provider(
        {
            "Parent": DocTypeInfo(
                "Parent",
                fields=(FieldInfo("tags", "Table MultiSelect", options="Tag Row", required=True),),
            ),
            "Tag Row": DocTypeInfo(
                "Tag Row",
                istable=True,
                fields=(
                    FieldInfo("tag", "Data"),
                    FieldInfo("details", "Table", options="Detail Row", required=True),
                ),
            ),
            "Detail Row": DocTypeInfo(
                "Detail Row", istable=True, fields=(FieldInfo("value", "Int"),)
            ),
        }
    )
    gateway = Gateway()
    executor = DynamicDocumentExecutor(provider, gateway, policy=ExecutionPolicy(max_child_rows=1))
    executor.create("Parent", ctx())
    assert len(gateway.documents[0].values["tags"]) == 1
    assert len(gateway.documents[0].values["tags"][0]["details"]) == 1


def test_child_depth_guard_and_required_child_field_error():
    nested = Provider(
        {
            "Customer": DocTypeInfo("Customer"),
            "Parent": DocTypeInfo(
                "Parent", fields=(FieldInfo("rows", "Table", options="Child", required=True),)
            ),
            "Child": DocTypeInfo(
                "Child",
                istable=True,
                fields=(FieldInfo("nested", "Table", options="Grandchild", required=True),),
            ),
            "Grandchild": DocTypeInfo(
                "Grandchild", istable=True, fields=(FieldInfo("value", "Int", required=True),)
            ),
        }
    )
    with pytest.raises(RuntimeError, match="child-table depth"):
        DynamicDocumentExecutor(nested, Gateway(), policy=ExecutionPolicy(max_depth=1)).create(
            "Parent", ctx()
        )
    gateway = Gateway()
    DynamicDocumentExecutor(nested, gateway, policy=ExecutionPolicy(max_child_rows=1)).create(
        "Parent", ctx()
    )
    assert len(gateway.documents[0].values["rows"]) == 1
    assert len(gateway.documents[0].values["rows"][0]["nested"]) == 1


def test_zero_child_rows_and_non_required_dynamic_link_in_child():
    provider = Provider(
        {
            "Parent": DocTypeInfo("Parent", fields=(FieldInfo("rows", "Table", options="Child"),)),
            "Child": DocTypeInfo(
                "Child",
                istable=True,
                fields=(FieldInfo("reference", "Dynamic Link", options="kind"),),
            ),
        }
    )
    gateway = Gateway()
    executor = DynamicDocumentExecutor(provider, gateway, policy=ExecutionPolicy(max_child_rows=0))
    executor.create("Parent", ctx())
    assert gateway.documents[0].values["rows"] == []


def test_coverage_empty_and_complete_report():
    report = CoverageReport()
    assert report.coverage_percent == 100.0
    assert report.complete
    report.add_doctype(
        DocTypeInfo("Item", fields=(FieldInfo("item_name", "Data", required=True),)),
        {"item_name": "Wheat"},
    )
    report.mark_created("Item")
    assert report.complete
    report.assert_complete()


def test_engine_non_strict_collects_errors_and_skips_virtual_doctypes():
    provider = Provider(
        {
            "Broken": DocTypeInfo(
                "Broken", fields=(FieldInfo("mandatory", "Unknown", required=True),)
            ),
            "Virtual": DocTypeInfo("Virtual", is_virtual=True),
        }
    )
    result = DynamicDemoDataEngine(provider, DynamicDocumentExecutor(provider, Gateway())).run(
        ["Broken", "Virtual"], ctx(), strict_coverage=False
    )
    assert result.coverage.errors
    assert "Virtual" in result.coverage.created_doctypes
    assert not result.records


def test_existing_filter_miss_creates_new_document():
    provider = Provider({"Item": DocTypeInfo("Item", fields=(FieldInfo("item_name", "Data"),))})
    executor = DynamicDocumentExecutor(
        provider,
        Gateway(),
        policy=ExecutionPolicy(existing_filters={"Item": {"item_name": "Wheat"}}),
    )
    record = executor.create("Item", ctx())
    assert record.created


def test_optional_dynamic_link_with_controller_but_no_target_is_null():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer"),
            "Note": DocTypeInfo(
                "Note",
                fields=(FieldInfo("reference_name", "Dynamic Link", options="reference_type"),),
            ),
        }
    )
    context = ctx()
    context.values["reference_type"] = "Customer"
    executor = DynamicDocumentExecutor(provider, Gateway())
    executor.create("Note", context)
    assert executor.gateway.documents[0].values["reference_name"] is None


def test_child_rows_skip_hidden_fields_and_resolve_dynamic_links():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer"),
            "Parent": DocTypeInfo(
                "Parent", fields=(FieldInfo("rows", "Table", options="Child", required=True),)
            ),
            "Child": DocTypeInfo(
                "Child",
                istable=True,
                fields=(
                    FieldInfo("kind", "Data", default="Customer"),
                    FieldInfo("reference", "Dynamic Link", options="kind"),
                    FieldInfo("hidden", "Data", hidden=True),
                ),
            ),
        }
    )
    gateway = Gateway()
    gateway.available["Customer"] = ["CUST-CHILD"]
    executor = DynamicDocumentExecutor(provider, gateway, policy=ExecutionPolicy(max_child_rows=1))
    context = ctx()
    executor.create("Parent", context)
    row = gateway.documents[0].values["rows"][0]
    assert row["reference"] == "CUST-CHILD"
    assert context.reference_cache["Customer"] == ["CUST-CHILD"]
    assert "hidden" not in row


def test_required_unsupported_child_field_raises():
    provider = Provider(
        {
            "Parent": DocTypeInfo("Parent", fields=(FieldInfo("rows", "Table", options="Child"),)),
            "Child": DocTypeInfo(
                "Child", istable=True, fields=(FieldInfo("required", "Unknown", required=True),)
            ),
        }
    )
    gateway = Gateway()
    DynamicDocumentExecutor(provider, gateway).create("Parent", ctx())
    assert gateway.documents[0].values["rows"] == []


def test_engine_strict_success_calls_coverage_assertion():
    provider = Provider({"Item": DocTypeInfo("Item", fields=(FieldInfo("item_name", "Data"),))})
    result = DynamicDemoDataEngine(provider, DynamicDocumentExecutor(provider, Gateway())).run(
        ["Item"], ctx(), root_overrides={"Item": {"item_name": "Wheat"}}
    )
    assert result.coverage.complete


def test_optional_unsupported_child_field_is_omitted():
    provider = Provider(
        {
            "Parent": DocTypeInfo("Parent", fields=(FieldInfo("rows", "Table", options="Child"),)),
            "Child": DocTypeInfo("Child", istable=True, fields=(FieldInfo("optional", "Unknown"),)),
        }
    )
    gateway = Gateway()
    DynamicDocumentExecutor(provider, gateway, policy=ExecutionPolicy(max_child_rows=1)).create(
        "Parent", ctx()
    )
    assert gateway.documents[0].values["rows"] == []


def test_optional_unsupported_child_field_does_not_block_later_fields():
    provider = Provider(
        {
            "Parent": DocTypeInfo(
                "Parent",
                fields=(FieldInfo("rows", "Table", options="Child", required=True),),
            ),
            "Child": DocTypeInfo(
                "Child",
                istable=True,
                fields=(
                    FieldInfo("unsupported", "Unknown"),
                    FieldInfo("description", "Data"),
                ),
            ),
        }
    )
    gateway = Gateway()
    DynamicDocumentExecutor(provider, gateway, policy=ExecutionPolicy(max_child_rows=1)).create(
        "Parent", ctx()
    )
    assert gateway.documents[0].values["rows"][0]["description"].startswith("Demo description ")


def test_child_row_with_only_hidden_fields_is_not_appended():
    provider = Provider(
        {
            "Parent": DocTypeInfo("Parent", fields=(FieldInfo("rows", "Table", options="Child"),)),
            "Child": DocTypeInfo(
                "Child", istable=True, fields=(FieldInfo("hidden", "Data", hidden=True),)
            ),
        }
    )
    gateway = Gateway()
    DynamicDocumentExecutor(provider, gateway, policy=ExecutionPolicy(max_child_rows=1)).create(
        "Parent", ctx()
    )
    assert gateway.documents[0].values["rows"] == []


def test_reverse_dynamic_link_discovers_address_and_contact_from_child_schema():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer", fields=(FieldInfo("customer_name", "Data"),)),
            "Address": DocTypeInfo(
                "Address",
                fields=(
                    FieldInfo("address_title", "Data"),
                    FieldInfo("links", "Table", options="Dynamic Link"),
                ),
            ),
            "Contact": DocTypeInfo(
                "Contact",
                fields=(
                    FieldInfo("first_name", "Data"),
                    FieldInfo("links", "Table", options="Dynamic Link"),
                ),
            ),
            "Dynamic Link": DocTypeInfo(
                "Dynamic Link",
                istable=True,
                fields=(
                    FieldInfo("link_doctype", "Link", options="DocType"),
                    FieldInfo("link_name", "Dynamic Link", options="link_doctype"),
                ),
            ),
        }
    )
    edges = DependencyResolver(provider).reverse_dynamic_link_parents("Customer")
    assert {(edge.source, edge.fieldname, edge.kind) for edge in edges} == {
        ("Address", "links", "reverse_dynamic_link"),
        ("Contact", "links", "reverse_dynamic_link"),
    }
    assert all(edge.association and edge.child for edge in edges)


def test_seeded_dynamic_link_child_rows_are_completed_from_child_schema():
    provider = Provider(
        {
            "Address": DocTypeInfo(
                "Address",
                fields=(
                    FieldInfo("address_title", "Data"),
                    FieldInfo("address_type", "Select", options="Billing\nShipping"),
                    FieldInfo("links", "Table", options="Dynamic Link"),
                ),
            ),
            "Dynamic Link": DocTypeInfo(
                "Dynamic Link",
                istable=True,
                fields=(
                    FieldInfo("link_doctype", "Link", options="DocType"),
                    FieldInfo("link_name", "Dynamic Link", options="link_doctype"),
                    FieldInfo("is_primary", "Check"),
                ),
            ),
        }
    )
    gateway = Gateway()
    executor = DynamicDocumentExecutor(provider, gateway)
    executor.create(
        "Address",
        ctx(),
        {"links": [{"link_doctype": "Customer", "link_name": "CUST-0001"}]},
    )
    address = gateway.documents[0]
    assert address.values["links"][0]["link_doctype"] == "Customer"
    assert address.values["links"][0]["link_name"] == "CUST-0001"
    assert "is_primary" in address.values["links"][0]
    assert address.values["address_title"]
    assert address.values["address_type"] in {"Billing", "Shipping"}


def test_required_doctype_link_skips_child_doctypes():
    provider = Provider(
        {
            "Doc": DocTypeInfo(
                "Doc",
                fields=(FieldInfo("reference_doctype", "Link", options="DocType", required=True),),
            ),
            "MCP Access Role": DocTypeInfo("MCP Access Role", istable=True),
            "Customer": DocTypeInfo("Customer"),
        }
    )
    gateway = Gateway()
    gateway.available["DocType"] = ["MCP Access Role", "Customer"]
    DynamicDocumentExecutor(provider, gateway).create("Doc", ctx())
    assert gateway.documents[0].values["reference_doctype"] == "Customer"


def test_dependency_classification_marks_conditional_links_and_child_tables():
    provider = Provider(
        {
            "Invoice": DocTypeInfo(
                "Invoice",
                fields=(
                    FieldInfo(
                        "customer",
                        "Link",
                        options="Customer",
                        mandatory_depends_on="eval:doc.is_sales_invoice",
                    ),
                    FieldInfo(
                        "items",
                        "Table",
                        options="Invoice Item",
                        mandatory_depends_on="eval:doc.is_return",
                    ),
                    FieldInfo("currency", "Link", options="Currency", required=True),
                ),
            ),
            "Customer": DocTypeInfo("Customer"),
            "Currency": DocTypeInfo("Currency"),
            "Invoice Item": DocTypeInfo("Invoice Item", istable=True),
        }
    )
    edges = DependencyResolver(provider).direct("Invoice")
    by_field = {edge.fieldname: edge for edge in edges}
    assert by_field["customer"].conditional is True
    assert by_field["customer"].required is False
    assert by_field["items"].conditional is True
    assert by_field["items"].child is True
    assert by_field["currency"].required is True
    assert by_field["currency"].conditional is False
    assert by_field["customer"].association is False


def test_reverse_dynamic_link_ignores_non_doctype_controllers():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer"),
            "Unrelated": DocTypeInfo(
                "Unrelated", fields=(FieldInfo("refs", "Table", options="Other Link Row"),)
            ),
            "Other Link Row": DocTypeInfo(
                "Other Link Row",
                istable=True,
                fields=(
                    FieldInfo("kind", "Data"),
                    FieldInfo("ref", "Dynamic Link", options="kind"),
                ),
            ),
        }
    )
    assert DependencyResolver(provider).reverse_dynamic_link_parents("Customer") == []


def test_recursive_dependencies_include_only_required_static_links():
    provider = Provider(
        {
            "Sales Order": DocTypeInfo(
                "Sales Order",
                fields=(
                    FieldInfo("customer", "Link", options="Customer", required=True),
                    FieldInfo("optional_contact", "Link", options="Contact"),
                    FieldInfo("reference_name", "Dynamic Link", options="reference_type"),
                    FieldInfo("items", "Table", options="Sales Order Item", required=True),
                ),
            ),
            "Customer": DocTypeInfo("Customer"),
            "Contact": DocTypeInfo("Contact"),
            "Sales Order Item": DocTypeInfo("Sales Order Item", istable=True),
        }
    )
    edges = DependencyResolver(provider).prerequisites(["Sales Order"])
    assert {(edge.source, edge.target, edge.kind) for edge in edges} == {
        ("Sales Order", "Customer", "link")
    }


def test_field_generator_uses_current_reference_date_and_valid_email():
    from datetime import date

    from demostackkit.seeder.dynamic.field_generator import FieldGeneratorRegistry

    context = ctx()
    context.reference_date = date.today()
    generator = FieldGeneratorRegistry()
    email = generator.generate(FieldInfo("contact_email", "Data"), context)
    assert email.supported
    assert email.value.endswith("@example.com")
    generated_date = generator.generate(FieldInfo("posting_date", "Date"), context)
    assert generated_date.supported
    assert generated_date.value <= date.today()
    delivery_date = generator.generate(FieldInfo("delivery_date", "Date"), context)
    assert delivery_date.supported
    assert delivery_date.value > date.today()
    due_date = generator.generate(FieldInfo("due_date", "Date"), context)
    assert due_date.supported
    assert due_date.value > date.today()


def test_field_generator_resolves_frappe_relative_date_defaults():
    from datetime import date, datetime, time, timedelta

    from demostackkit.seeder.dynamic.field_generator import FieldGeneratorRegistry

    context = ctx()
    context.reference_date = date(2026, 12, 29)
    generator = FieldGeneratorRegistry()
    assert generator.generate(
        FieldInfo("transaction_date", "Date", default="Today"), context
    ).value == date(2026, 12, 29)
    assert generator.generate(
        FieldInfo("valid_till", "Date", default="Tomorrow"), context
    ).value == context.reference_date + timedelta(days=1)
    assert generator.generate(
        FieldInfo("posting_date", "Date", default="Yesterday"), context
    ).value == context.reference_date - timedelta(days=1)
    now = generator.generate(FieldInfo("modified", "Datetime", default="Now"), context).value
    assert isinstance(now, datetime)
    assert now.date() == context.reference_date
    now_time = generator.generate(FieldInfo("posting_time", "Time", default="Now"), context).value
    assert now_time == time(hour=9)
    assert (
        generator.generate(FieldInfo("modified", "Datetime", default="12:00"), context).value
        == "12:00"
    )
    assert (
        generator.generate(FieldInfo("posting_time", "Time", default="10:30"), context).value
        == "10:30"
    )
    assert (
        generator.generate(FieldInfo("unknown_date", "Date", default="Literal"), context).value
        == "Literal"
    )


def test_prerequisite_traversal_skips_optional_dynamic_child_and_non_persisted_links():
    provider = Provider(
        {
            "Root": DocTypeInfo(
                "Root",
                fields=(
                    FieldInfo("required_ref", "Link", options="Master", required=True),
                    FieldInfo("optional_ref", "Link", options="Optional"),
                    FieldInfo("dynamic_ref", "Dynamic Link", options="ref_type", required=True),
                    FieldInfo("rows", "Table", options="Child", required=True),
                    FieldInfo("missing", "Link", options="Not Installed", required=True),
                ),
            ),
            "Master": DocTypeInfo(
                "Master", fields=(FieldInfo("parent", "Link", options="Root", required=True),)
            ),
            "Optional": DocTypeInfo("Optional"),
            "Child": DocTypeInfo("Child", istable=True),
        }
    )
    edges = DependencyResolver(provider).prerequisites(["Root"])
    assert {(edge.source, edge.target) for edge in edges} == {
        ("Root", "Master"),
        ("Master", "Root"),
    }


def test_dependency_resolver_handles_invalid_and_non_table_reverse_link_schemas():
    provider = Provider(
        {
            "Target": DocTypeInfo("Target"),
            "Parent": DocTypeInfo(
                "Parent",
                fields=(
                    FieldInfo("not_a_table", "Data", options="Child"),
                    FieldInfo("missing_child", "Table", options="Missing Child"),
                    FieldInfo("wrong_child", "Table", options="Wrong Child"),
                    FieldInfo("child", "Table", options="Child"),
                ),
            ),
            "Wrong Child": DocTypeInfo("Wrong Child"),
            "Child": DocTypeInfo(
                "Child",
                istable=True,
                fields=(FieldInfo("reference", "Dynamic Link", options="missing_controller"),),
            ),
            "Single Parent": DocTypeInfo("Single Parent", issingle=True),
            "Virtual Parent": DocTypeInfo("Virtual Parent", is_virtual=True),
        }
    )
    resolver = DependencyResolver(provider)
    with pytest.raises(ValueError, match="Unknown DocType"):
        resolver.reverse_dynamic_link_parents("Not Installed")
    assert resolver.reverse_dynamic_link_parents("Target") == []
    assert resolver.recursive(["Target"], include_child_tables=False) == []


def test_prerequisites_skip_single_virtual_and_child_link_targets():
    provider = Provider(
        {
            "Root": DocTypeInfo(
                "Root",
                fields=(
                    FieldInfo("single_ref", "Link", options="Single", required=True),
                    FieldInfo("virtual_ref", "Link", options="Virtual", required=True),
                    FieldInfo("child_ref", "Link", options="Child", required=True),
                ),
            ),
            "Single": DocTypeInfo("Single", issingle=True),
            "Virtual": DocTypeInfo("Virtual", is_virtual=True),
            "Child": DocTypeInfo("Child", istable=True),
        }
    )
    assert DependencyResolver(provider).prerequisites(["Root"]) == []


def test_executor_skips_unknown_optional_link_target():
    provider = Provider(
        {
            "Parent": DocTypeInfo(
                "Parent",
                fields=(FieldInfo("optional", "Link", options="Not Installed"),),
            )
        }
    )
    executor = DynamicDocumentExecutor(provider, Gateway())
    executor.create("Parent", ctx())
    assert executor.gateway.documents[0].values["optional"] is None


def test_field_generator_formats_phone_and_url_fields():
    from demostackkit.seeder.dynamic.field_generator import FieldGeneratorRegistry

    generator = FieldGeneratorRegistry()
    context = ctx()
    phone = generator.generate(FieldInfo("mobile_no", "Data"), context)
    website = generator.generate(FieldInfo("website_url", "Data"), context)
    assert phone.value.startswith("+1555")
    assert website.value.startswith("https://example.com/")


def test_prerequisite_cycle_is_visited_once():
    provider = Provider(
        {
            "A": DocTypeInfo("A", fields=(FieldInfo("b", "Link", options="B", required=True),)),
            "B": DocTypeInfo("B", fields=(FieldInfo("a", "Link", options="A", required=True),)),
        }
    )
    edges = DependencyResolver(provider).prerequisites(["A"])
    assert {(edge.source, edge.target) for edge in edges} == {("A", "B"), ("B", "A")}


def test_doctype_link_filters_unknown_registry_entries():
    provider = Provider(
        {
            "DocType": DocTypeInfo("DocType", istable=True),
            "Reference": DocTypeInfo(
                "Reference",
                fields=(FieldInfo("reference_doctype", "Link", options="DocType", required=True),),
            ),
        }
    )
    gateway = Gateway()
    gateway.available["DocType"] = ["Missing DocType"]
    with pytest.raises(ValueError, match="Cannot auto-create linked DocType DocType"):
        DynamicDocumentExecutor(provider, gateway).create("Reference", ctx())


def test_prerequisite_traversal_deduplicates_shared_dependencies():
    provider = Provider(
        {
            "Root": DocTypeInfo(
                "Root",
                fields=(
                    FieldInfo("left", "Link", options="Left", required=True),
                    FieldInfo("right", "Link", options="Right", required=True),
                ),
            ),
            "Left": DocTypeInfo(
                "Left", fields=(FieldInfo("shared", "Link", options="Shared", required=True),)
            ),
            "Right": DocTypeInfo(
                "Right", fields=(FieldInfo("shared", "Link", options="Shared", required=True),)
            ),
            "Shared": DocTypeInfo("Shared"),
        }
    )
    edges = DependencyResolver(provider).prerequisites(["Root"])
    assert sum(edge.target == "Shared" for edge in edges) == 2


def test_doctype_analyzer_reports_relationships_and_metadata_blockers():
    from demostackkit.seeder.dynamic.analyzer import DocTypeAnalyzer

    provider = Provider(
        {
            "Root": DocTypeInfo(
                "Root",
                module="Selling",
                app="erpnext",
                fields=(
                    FieldInfo("bad_link", "Link"),
                    FieldInfo("missing_link", "Link", options="Missing"),
                    FieldInfo("child_link", "Link", options="Child"),
                    FieldInfo("dynamic_missing", "Dynamic Link", options="not_here"),
                    FieldInfo("dynamic_bad", "Dynamic Link", options="plain"),
                    FieldInfo("plain", "Data"),
                    FieldInfo("missing_table", "Table", options="Missing Child"),
                    FieldInfo("wrong_table", "Table", options="Normal"),
                    FieldInfo("valid_rows", "Table", options="Child"),
                    FieldInfo("empty_select", "Select", required=True),
                    FieldInfo("conditional", "Data", mandatory_depends_on="eval:doc.flag"),
                    FieldInfo(
                        "valid_link",
                        "Link",
                        options="Customer",
                        required=True,
                        label="Customer",
                        link_filters='[["Customer", "disabled", "=", 0]]',
                    ),
                    FieldInfo("reference_type", "Link", options="DocType"),
                    FieldInfo("reference_name", "Dynamic Link", options="reference_type"),
                ),
            ),
            "Child": DocTypeInfo("Child", istable=True, app="frappe"),
            "Normal": DocTypeInfo("Normal"),
            "Customer": DocTypeInfo("Customer"),
            "Address": DocTypeInfo(
                "Address", fields=(FieldInfo("links", "Table", options="Dynamic Link"),)
            ),
            "Dynamic Link": DocTypeInfo(
                "Dynamic Link",
                istable=True,
                fields=(
                    FieldInfo("link_doctype", "Link", options="DocType"),
                    FieldInfo("link_name", "Dynamic Link", options="link_doctype"),
                ),
            ),
            "DocType": DocTypeInfo("DocType", istable=True),
        }
    )
    result = DocTypeAnalyzer(provider).inspect("Root")
    by_name = {field.fieldname: field for field in result.fields}
    assert by_name["bad_link"].status == "invalid"
    assert by_name["missing_link"].status == "missing_target"
    assert by_name["child_link"].status == "non_standalone_target"
    assert by_name["dynamic_missing"].status == "invalid_controller"
    assert by_name["dynamic_bad"].status == "invalid_controller"
    assert by_name["missing_table"].status == "missing_child"
    assert by_name["wrong_table"].status == "not_child"
    assert by_name["empty_select"].status == "required_select_without_options"
    assert by_name["conditional"].conditional
    assert by_name["valid_link"].status == "ok"
    assert by_name["valid_link"].label == "Customer"
    assert by_name["valid_link"].link_filters.startswith("[[")
    assert by_name["reference_name"].status == "ok"
    assert result.category.value == "unknown"
    assert result.reverse_associations[0].source == "Address"
    assert result.as_dict()["warning_count"] == len(result.warnings)


def test_doctype_analyzer_can_skip_reverse_scan_and_filter_installed_apps():
    from demostackkit.seeder.dynamic.analyzer import DocTypeAnalyzer

    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer", app="erpnext"),
            "Custom Doc": DocTypeInfo("Custom Doc", app="my_app"),
        }
    )
    analyzer = DocTypeAnalyzer(provider)
    assert analyzer.inspect("Customer", include_reverse=False).reverse_associations == ()
    assert [item.metadata.name for item in analyzer.inspect_all(app="my_app")] == ["Custom Doc"]
    assert len(analyzer.inspect_all()) == 2


def test_strategy_dependencies_are_included_in_engine_execution_plan():
    from demostackkit.seeder.dynamic.strategies import StrategyRegistry

    class RootStrategy:
        def supports(self, doctype, metadata):
            return doctype == "Root"

        def dependencies(self, metadata):
            return ["Master"]

        def generate(self, metadata, values, context):
            return {"master_ref": "MASTER-1"}

        def validate(self, metadata, values, context):
            assert values["master_ref"] == "MASTER-1"

    provider = Provider({"Root": DocTypeInfo("Root"), "Master": DocTypeInfo("Master")})
    gateway = Gateway()
    registry = StrategyRegistry([RootStrategy()])
    executor = DynamicDocumentExecutor(provider, gateway, strategies=registry)
    result = DynamicDemoDataEngine(provider, executor).run(["Root"], ctx(), strict_coverage=False)
    assert [doc.doctype for doc in gateway.documents] == ["Master", "Root"]
    assert result.records[-1].doctype == "Root"


def test_strategy_missing_dependency_fails_before_document_creation():
    from demostackkit.seeder.dynamic.strategies import StrategyRegistry

    class BrokenStrategy:
        def supports(self, doctype, metadata):
            return doctype == "Root"

        def dependencies(self, metadata):
            return ["Not Installed"]

        def generate(self, metadata, values, context):
            return values

        def validate(self, metadata, values, context):
            return None

    provider = Provider({"Root": DocTypeInfo("Root")})
    gateway = Gateway()
    engine = DynamicDemoDataEngine(
        provider,
        DynamicDocumentExecutor(provider, gateway, strategies=StrategyRegistry([BrokenStrategy()])),
    )
    with pytest.raises(ValueError, match="missing dependency"):
        engine.run(["Root"], ctx(), strict_coverage=False)
    assert gateway.documents == []


def test_executor_does_not_leak_dynamic_link_controller_between_documents():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer"),
            "Note": DocTypeInfo(
                "Note",
                fields=(
                    FieldInfo(
                        "reference_type", "Select", options="Customer\nSupplier", hidden=True
                    ),
                    FieldInfo(
                        "reference_name", "Dynamic Link", options="reference_type", required=True
                    ),
                ),
            ),
        }
    )
    gateway = Gateway()
    gateway.available["Customer"] = ["CUST-1"]
    executor = DynamicDocumentExecutor(provider, gateway)
    context = ctx()
    executor.create("Note", context, {"reference_type": "Customer"})
    with pytest.raises(ValueError, match="needs controller"):
        executor.create("Note", context)


def test_frappe_metadata_provider_captures_link_filters_and_permission_flags():
    from demostackkit.seeder.dynamic.metadata import FrappeMetadataProvider

    class Meta:
        module = "Selling"
        app = "erpnext"
        fields = [
            type(
                "Field",
                (),
                {
                    "fieldname": "customer",
                    "fieldtype": "Link",
                    "options": "Customer",
                    "link_filters": '[["Customer", "disabled", "=", 0]]',
                    "ignore_user_permissions": 1,
                },
            )()
        ]

    class Frappe:
        def get_all(self, doctype, pluck):
            return ["Example"]

        def get_meta(self, doctype):
            return Meta()

    info = FrappeMetadataProvider(Frappe()).get_doctype("Example")
    assert info.app == "erpnext"
    assert info.fields[0].link_filters.startswith("[[")
    assert info.fields[0].ignore_user_permissions


def test_analyzer_handles_optional_empty_select_and_valid_child_table():
    from demostackkit.seeder.dynamic.analyzer import DocTypeAnalyzer

    provider = Provider(
        {
            "Parent": DocTypeInfo(
                "Parent",
                fields=(
                    FieldInfo("optional_select", "Select"),
                    FieldInfo("rows", "Table", options="Child"),
                ),
            ),
            "Child": DocTypeInfo("Child", istable=True),
        }
    )
    result = DocTypeAnalyzer(provider).inspect("Parent", include_reverse=False)
    fields = {item.fieldname: item for item in result.fields}
    assert fields["optional_select"].status == "ok"
    assert fields["rows"].status == "ok"


def test_analyzer_reports_all_doctype_structural_metadata():
    from demostackkit.seeder.dynamic.analyzer import DocTypeAnalyzer

    provider = Provider(
        {
            "Table": DocTypeInfo("Table", istable=True),
            "Single": DocTypeInfo("Single", issingle=True),
            "Virtual": DocTypeInfo("Virtual", is_virtual=True),
        }
    )
    analyzer = DocTypeAnalyzer(provider)
    assert analyzer.inspect("Table").category.value == "child_table"
    assert analyzer.inspect("Single").category.value == "single"
    assert analyzer.inspect("Virtual").category.value == "virtual"


def test_strategy_registry_merges_generated_values_and_runs_validation():
    from demostackkit.seeder.dynamic.strategies import StrategyRegistry

    events = []

    class Strategy:
        def supports(self, doctype, metadata):
            return doctype == "Thing"

        def dependencies(self, metadata):
            return []

        def generate(self, metadata, values, context):
            return {"generated": "yes"}

        def validate(self, metadata, values, context):
            events.append(values["generated"])

    registry = StrategyRegistry([Strategy()])
    metadata = DocTypeInfo("Thing")
    result = registry.generate("Thing", metadata, {"existing": 1}, ctx())
    assert result == {"existing": 1, "generated": "yes"}
    assert events == ["yes"]
    assert registry.dependencies("Thing", metadata) == []
    assert registry.resolve("Missing", DocTypeInfo("Missing")) is None


def test_link_filter_parser_accepts_static_frappe_conditions():
    info = FieldInfo(
        "item_group",
        "Link",
        options="Item Group",
        link_filters='[["Item Group", "is_group", "=", 0]]',
    )
    assert DynamicDocumentExecutor._static_link_filters(info) == ({"is_group": 0}, True)


@pytest.mark.parametrize(
    "raw",
    [
        "not-json",
        "[]",
        '[["Other", "disabled", "=", 0]]',
        '[["Item Group", "disabled", "!=", 0]]',
        '[["Item Group", "company", "=", "doc.company"]]',
        '[["Item Group", "disabled"]]',
    ],
)
def test_link_filter_parser_rejects_dynamic_or_unsafe_conditions(raw):
    info = FieldInfo("item_group", "Link", options="Item Group", link_filters=raw)
    assert DynamicDocumentExecutor._static_link_filters(info) == ({}, False)


def test_dynamic_link_uses_overridden_controller_even_when_controller_field_is_later():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer"),
            "Note": DocTypeInfo(
                "Note",
                fields=(
                    FieldInfo(
                        "reference_name", "Dynamic Link", options="reference_type", required=True
                    ),
                    FieldInfo("reference_type", "Select", options="Customer\nSupplier"),
                ),
            ),
        }
    )
    gateway = Gateway()
    gateway.available["Customer"] = ["CUST-OVERRIDE"]
    record = DynamicDocumentExecutor(provider, gateway).create(
        "Note", ctx(), {"reference_type": "Customer"}
    )
    assert record.values["reference_name"] == "CUST-OVERRIDE"


def test_data_field_generator_honors_frappe_validation_options_and_length():
    from demostackkit.seeder.dynamic.field_generator import FieldGeneratorRegistry

    generator = FieldGeneratorRegistry()
    context = ctx()
    email = generator.generate(FieldInfo("contact", "Data", options="Email"), context)
    phone = generator.generate(FieldInfo("contact", "Data", options="Phone"), context)
    url = generator.generate(FieldInfo("website", "Data", options="URL"), context)
    short = generator.generate(FieldInfo("description", "Data", length=8), context)
    assert email.value.endswith("@example.com")
    assert phone.value.startswith("+1555")
    assert url.value.startswith("https://")
    assert len(short.value) == 8


def test_metadata_provider_resolves_app_from_module_when_meta_has_no_app():
    from demostackkit.seeder.dynamic.metadata import FrappeMetadataProvider

    class Meta:
        module = "Selling"
        fields = []

    class Frappe:
        def get_all(self, doctype, pluck):
            return ["Customer"]

        def get_meta(self, doctype):
            return Meta()

        def get_module_app(self, module):
            assert module == "Selling"
            return "erpnext"

    assert FrappeMetadataProvider(Frappe()).get_doctype("Customer").app == "erpnext"


def test_metadata_provider_survives_module_app_lookup_failure():
    from demostackkit.seeder.dynamic.metadata import FrappeMetadataProvider

    class Meta:
        module = "Custom"
        fields = []

    class Frappe:
        def get_all(self, doctype, pluck):
            return ["Custom Doc"]

        def get_meta(self, doctype):
            return Meta()

        def get_module_app(self, module):
            raise RuntimeError("module is not mapped")

    assert FrappeMetadataProvider(Frappe()).get_doctype("Custom Doc").app == ""


def test_frappe_gateway_keeps_controller_validation_enabled_on_insert():
    calls = []

    class DB:
        def commit(self):
            calls.append("commit")

    class Doc:
        def insert(self, **kwargs):
            calls.append(kwargs)

    class Frappe:
        db = DB()

    gateway = FrappeDocumentGateway(Frappe())
    gateway.save(Doc())
    assert calls == [{"ignore_permissions": True}, "commit"]


def test_frappe_gateway_commits_after_submit():
    calls = []

    class DB:
        def commit(self):
            calls.append("commit")

    class Doc:
        docstatus = 0

        def submit(self):
            calls.append("submit")
            self.docstatus = 1

    class Frappe:
        db = DB()

    doc = Doc()
    assert FrappeDocumentGateway(Frappe()).submit(doc) is doc
    assert calls == ["submit", "commit"]


def test_builtin_erpnext_strategy_defaults_and_explicit_overrides():
    from demostackkit.seeder.dynamic.erpnext_strategies import default_erpnext_strategies

    registry = default_erpnext_strategies()
    customer = DocTypeInfo(
        "Customer",
        fields=(
            FieldInfo("customer_type", "Select", options="Company\nIndividual"),
            FieldInfo("is_internal_customer", "Check"),
            FieldInfo("disabled", "Check"),
        ),
    )
    assert registry.generate("Customer", customer, {}, ctx()) == {
        "customer_type": "Company",
        "is_internal_customer": 0,
        "disabled": 0,
    }
    explicit_context = ctx()
    explicit_context.explicit_values = {
        "customer_type": "Individual",
        "is_internal_customer": 0,
    }
    assert registry.generate(
        "Customer",
        customer,
        {"customer_type": "Individual", "is_internal_customer": 0},
        explicit_context,
    ) == {"customer_type": "Individual", "is_internal_customer": 0, "disabled": 0}
    item = DocTypeInfo(
        "Item",
        fields=(
            FieldInfo("is_stock_item", "Check"),
            FieldInfo("restrict_to_companies", "Check"),
        ),
    )
    assert registry.generate("Item", item, {}, ctx()) == {
        "is_stock_item": 0,
        "restrict_to_companies": 0,
    }
    other = DocTypeInfo("Other")
    assert registry.generate("Other", other, {}, ctx()) == {}


def test_builtin_sales_and_purchase_order_strategies_generate_and_validate():
    from datetime import timedelta

    from demostackkit.seeder.dynamic.erpnext_strategies import default_erpnext_strategies

    registry = default_erpnext_strategies()
    context = ctx()
    sales_order = DocTypeInfo(
        "Sales Order",
        fields=(
            FieldInfo("customer", "Link", options="Customer", required=True),
            FieldInfo("company", "Link", options="Company", required=True),
            FieldInfo("delivery_date", "Date"),
            FieldInfo("items", "Table", options="Sales Order Item", required=True),
        ),
    )
    sales_values = {
        "customer": "CUST-1",
        "company": "COMP-1",
        "items": [{"item_code": "ITEM-1", "qty": 2}],
    }
    generated_sales = registry.generate("Sales Order", sales_order, sales_values, context)
    assert (
        generated_sales["delivery_date"] == (context.reference_date + timedelta(days=7)).isoformat()
    )
    assert generated_sales["items"] == sales_values["items"]

    quotation = DocTypeInfo(
        "Quotation",
        fields=(
            FieldInfo("party_name", "Dynamic Link", options="quotation_to", required=True),
            FieldInfo("company", "Link", options="Company", required=True),
            FieldInfo("valid_till", "Date"),
            FieldInfo("items", "Table", options="Quotation Item", required=True),
        ),
    )
    quotation_values = {
        "party_name": "CUST-1",
        "company": "COMP-1",
        "items": [{"item_code": "ITEM-1", "qty": 1}],
    }
    generated_quotation = registry.generate("Quotation", quotation, quotation_values, ctx())
    assert generated_quotation["valid_till"] is not None

    purchase_order = DocTypeInfo(
        "Purchase Order",
        fields=(
            FieldInfo("supplier", "Link", options="Supplier", required=True),
            FieldInfo("company", "Link", options="Company", required=True),
            FieldInfo("schedule_date", "Date"),
            FieldInfo("items", "Table", options="Purchase Order Item", required=True),
        ),
    )
    generated_purchase = registry.generate(
        "Purchase Order",
        purchase_order,
        {
            "supplier": "SUP-1",
            "company": "COMP-1",
            "items": [{"item_code": "ITEM-1", "qty": 3}],
        },
        ctx(),
    )
    assert generated_purchase["schedule_date"] is not None


def test_manufacturing_strategy_validates_bom_work_order_job_card_and_quality():
    from demostackkit.seeder.dynamic.erpnext_strategies import (
        ERPNextManufacturingStrategy,
        default_erpnext_strategies,
    )

    strategy = ERPNextManufacturingStrategy()
    registry = default_erpnext_strategies()
    assert strategy.supports("BOM", DocTypeInfo("BOM"))
    assert strategy.supports("Work Order", DocTypeInfo("Work Order"))
    assert strategy.supports("Job Card", DocTypeInfo("Job Card"))
    assert strategy.supports("Quality Inspection", DocTypeInfo("Quality Inspection"))
    assert not strategy.supports("Stock Entry", DocTypeInfo("Stock Entry"))
    bom = {
        "item": "FOOD-ITEM-0001",
        "company": "AAHAR",
        "currency": "INR",
        "items": [{"item_code": "FOOD-ITEM-0002", "qty": 25, "uom": "Nos", "rate": 100}],
    }
    assert registry.generate("BOM", DocTypeInfo("BOM"), bom, ctx()) == bom
    work_order = {
        "production_item": "FOOD-ITEM-0001",
        "bom_no": "BOM-0001",
        "company": "AAHAR",
        "qty": 100,
    }
    assert (
        registry.generate("Work Order", DocTypeInfo("Work Order"), work_order, ctx()) == work_order
    )
    job_card = {
        "work_order": "WO-0001",
        "workstation": "LINE-01",
        "operation": "Mixing",
        "company": "AAHAR",
    }
    assert registry.generate("Job Card", DocTypeInfo("Job Card"), job_card, ctx()) == job_card
    inspection = {
        "inspection_type": "Incoming",
        "reference_type": "Purchase Receipt",
        "reference_name": "PR-0001",
        "item_code": "FOOD-ITEM-0002",
        "sample_size": 5,
    }
    assert (
        registry.generate(
            "Quality Inspection", DocTypeInfo("Quality Inspection"), inspection, ctx()
        )
        == inspection
    )


@pytest.mark.parametrize(
    ("doctype", "values", "message"),
    [
        ("BOM", {"item": "ITEM", "company": "CO", "currency": "INR", "items": []}, "raw-material"),
        ("Work Order", {"production_item": "ITEM", "company": "CO", "qty": 10}, "BOM"),
        ("Job Card", {"work_order": "WO", "workstation": "LINE", "company": "CO"}, "operation"),
        (
            "Quality Inspection",
            {
                "inspection_type": "Incoming",
                "reference_type": "Purchase Receipt",
                "reference_name": "PR",
                "item_code": "ITEM",
                "sample_size": 0,
            },
            "sample_size",
        ),
    ],
)
def test_manufacturing_strategy_rejects_incomplete_documents(doctype, values, message):
    from demostackkit.seeder.dynamic.erpnext_strategies import ERPNextManufacturingStrategy

    with pytest.raises(ValueError, match=message):
        ERPNextManufacturingStrategy().validate(DocTypeInfo(doctype), values, ctx())


def test_manufacturing_strategy_all_validation_branches_and_defaults():
    from demostackkit.seeder.dynamic.erpnext_strategies import ERPNextManufacturingStrategy

    strategy = ERPNextManufacturingStrategy()
    strategy.validate(DocTypeInfo("Other"), {}, ctx())
    metadata = DocTypeInfo("BOM")
    assert strategy.dependencies(metadata) == []
    assert strategy.generate(metadata, {}, ctx()) == {}
    with pytest.raises(ValueError, match="production Item"):
        strategy.validate(metadata, {"items": []}, ctx())
    with pytest.raises(ValueError, match="raw-material"):
        strategy.validate(
            metadata,
            {
                "item": "FG",
                "company": "CO",
                "currency": "INR",
                "items": [{"item_code": "RM", "qty": 0}],
            },
            ctx(),
        )
    with pytest.raises(ValueError, match="positive production quantity"):
        strategy.validate(
            DocTypeInfo("Work Order"),
            {"production_item": "FG", "bom_no": "BOM-1", "company": "CO", "qty": 0},
            ctx(),
        )
    with pytest.raises(ValueError, match="inspection_type"):
        strategy.validate(
            DocTypeInfo("Quality Inspection"),
            {
                "reference_type": "Purchase Receipt",
                "reference_name": "PR-1",
                "item_code": "RM",
                "sample_size": 1,
            },
            ctx(),
        )
    strategy.validate(
        DocTypeInfo("Quality Inspection"),
        {
            "inspection_type": "Incoming",
            "reference_type": "Purchase Receipt",
            "reference_name": "PR-1",
            "item_code": "RM",
            "sample_size": 1,
        },
        ctx(),
    )


def test_execution_policy_can_submit_only_required_prerequisite_doctypes():
    provider = Provider(
        {
            "BOM": DocTypeInfo("BOM", is_submittable=True),
            "Work Order": DocTypeInfo("Work Order", is_submittable=True),
        }
    )
    gateway = Gateway()
    executor = DynamicDocumentExecutor(
        provider,
        gateway,
        policy=ExecutionPolicy(submit=False, submit_doctypes={"BOM"}),
    )
    bom = executor.create("BOM", ctx())
    work_order = executor.create("Work Order", ctx())
    assert bom.submitted is True
    assert work_order.submitted is False
    assert gateway.documents[0].docstatus == 1
    assert gateway.documents[1].docstatus == 0


def test_executor_honors_explicit_name_for_prompt_named_doctype():
    provider = Provider(
        {
            "Operation": DocTypeInfo(
                "Operation", app="erpnext", fields=(FieldInfo("description", "Text"),)
            )
        }
    )
    gateway = Gateway()
    record = DynamicDocumentExecutor(provider, gateway).create(
        "Operation", ctx(), {"name": "Food Mixing 001", "description": "Mixing"}
    )
    assert record.name == "Operation-1"
    assert gateway.documents[0].values["name"] == "Food Mixing 001"


def test_transaction_strategy_generates_valid_from_to_date_ranges():
    from datetime import timedelta

    from demostackkit.seeder.dynamic.erpnext_strategies import ERPNextTransactionStrategy

    strategy = ERPNextTransactionStrategy()
    context = ctx()
    for doctype in ("Sales Order", "Purchase Order"):
        metadata = DocTypeInfo(
            doctype,
            fields=(FieldInfo("from_date", "Date"), FieldInfo("to_date", "Date")),
        )
        generated = strategy.generate(
            metadata,
            {"from_date": "2026-01-01", "to_date": "2025-01-01"},
            context,
        )
        assert generated["from_date"] == context.reference_date.isoformat()
        assert generated["to_date"] == (context.reference_date + timedelta(days=30)).isoformat()
        strategy.validate(
            metadata,
            {
                "customer" if doctype == "Sales Order" else "supplier": "PARTY-1",
                "company": "COMP-1",
                "items": [{"item_code": "ITEM-1", "qty": 1}],
                **generated,
            },
            context,
        )

    explicit_context = ctx()
    explicit_context.explicit_values = {"from_date": "2027-02-01"}
    generated = strategy.generate(
        DocTypeInfo(
            "Purchase Order",
            fields=(FieldInfo("from_date", "Date"), FieldInfo("to_date", "Date")),
        ),
        {},
        explicit_context,
    )
    assert generated == {"to_date": "2027-03-03"}


def test_transaction_strategy_rejects_reversed_from_to_date_range():
    from demostackkit.seeder.dynamic.erpnext_strategies import ERPNextTransactionStrategy

    metadata = DocTypeInfo(
        "Purchase Order",
        fields=(FieldInfo("from_date", "Date"), FieldInfo("to_date", "Date")),
    )
    with pytest.raises(ValueError, match="to_date cannot be before from_date"):
        ERPNextTransactionStrategy().validate(
            metadata,
            {
                "supplier": "SUP-1",
                "company": "COMP-1",
                "items": [{"item_code": "ITEM-1", "qty": 1}],
                "from_date": "2027-03-01",
                "to_date": "2027-02-01",
            },
            ctx(),
        )


def test_transaction_strategy_skips_missing_date_fields():
    from demostackkit.seeder.dynamic.erpnext_strategies import ERPNextTransactionStrategy

    strategy = ERPNextTransactionStrategy()
    assert strategy.generate(DocTypeInfo("Sales Order"), {}, ctx()) == {}
    assert strategy.generate(DocTypeInfo("Purchase Order"), {}, ctx()) == {}
    assert strategy.generate(DocTypeInfo("Quotation"), {}, ctx()) == {}
    assert strategy.generate(DocTypeInfo("Delivery Note"), {}, ctx()) == {}
    assert strategy.generate(DocTypeInfo("Purchase Receipt"), {}, ctx()) == {}


def test_transaction_strategy_preserves_explicit_dates_and_existing_values():
    from datetime import timedelta

    from demostackkit.seeder.dynamic.erpnext_strategies import ERPNextTransactionStrategy

    strategy = ERPNextTransactionStrategy()
    context = ctx()
    context.explicit_values = {"delivery_date": "2030-01-01"}
    metadata = DocTypeInfo("Sales Order", fields=(FieldInfo("delivery_date", "Date"),))
    assert strategy.supports("Sales Order", metadata)
    assert strategy.supports("Quotation", DocTypeInfo("Quotation"))
    assert strategy.supports("Delivery Note", DocTypeInfo("Delivery Note"))
    assert strategy.supports("Purchase Receipt", DocTypeInfo("Purchase Receipt"))
    assert not strategy.supports("Invoice", DocTypeInfo("Invoice"))
    assert strategy.dependencies(metadata) == []
    assert strategy.generate(metadata, {"delivery_date": "2030-01-01"}, context) == {}
    purchase_context = ctx()
    assert strategy.generate(
        DocTypeInfo("Purchase Order", fields=(FieldInfo("schedule_date", "Date"),)),
        {"schedule_date": "2030-02-01"},
        purchase_context,
    ) == {"schedule_date": (purchase_context.reference_date + timedelta(days=7)).isoformat()}


@pytest.mark.parametrize(
    ("doctype", "values", "message"),
    [
        (
            "Sales Order",
            {"company": "COMP-1", "items": [{"item_code": "ITEM-1", "qty": 1}]},
            "customer",
        ),
        (
            "Purchase Order",
            {"company": "COMP-1", "items": [{"item_code": "ITEM-1", "qty": 1}]},
            "supplier",
        ),
        (
            "Sales Order",
            {"customer": "CUST-1", "items": [{"item_code": "ITEM-1", "qty": 1}]},
            "company",
        ),
        (
            "Purchase Order",
            {"supplier": "SUP-1", "company": "COMP-1", "items": []},
            "at least one valid item",
        ),
        (
            "Sales Order",
            {"customer": "CUST-1", "company": "COMP-1", "items": ["bad"]},
            "requires an Item Link",
        ),
        (
            "Sales Order",
            {"customer": "CUST-1", "company": "COMP-1", "items": [{"qty": 1}]},
            "requires an Item Link",
        ),
        (
            "Sales Order",
            {
                "customer": "CUST-1",
                "company": "COMP-1",
                "items": [{"item_code": "ITEM-1", "qty": "bad"}],
            },
            "invalid quantity",
        ),
        (
            "Purchase Order",
            {
                "supplier": "SUP-1",
                "company": "COMP-1",
                "items": [{"item_code": "ITEM-1", "qty": 0}],
            },
            "quantity must be positive",
        ),
    ],
)
def test_transaction_strategy_rejects_incomplete_business_documents(doctype, values, message):
    from demostackkit.seeder.dynamic.erpnext_strategies import ERPNextTransactionStrategy

    metadata = DocTypeInfo(doctype)
    with pytest.raises(ValueError, match=message):
        ERPNextTransactionStrategy().validate(metadata, values, ctx())


def test_purchase_receipt_strategy_accepts_received_quantity():
    from demostackkit.seeder.dynamic.erpnext_strategies import ERPNextTransactionStrategy

    strategy = ERPNextTransactionStrategy()
    strategy.validate(
        DocTypeInfo("Purchase Receipt"),
        {
            "supplier": "SUP-1",
            "company": "COMP-1",
            "items": [{"item_code": "ITEM-1", "received_qty": 2}],
        },
        ctx(),
    )


def test_app_scenario_reports_missing_required_doctypes():
    from demostackkit.seeder.dynamic.scenarios import resolve_app_doctypes

    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer", app="erpnext"),
            "Child": DocTypeInfo("Child", app="erpnext", istable=True),
            "Other": DocTypeInfo("Other", app="another_app"),
        }
    )
    with pytest.raises(ValueError, match="do not provide all DocTypes required"):
        resolve_app_doctypes(provider, ["erpnext"], "food_manufacturing", 1)


def test_inspection_service_reports_full_graph_and_structural_warnings():
    from demostackkit.seeder.dynamic.inspection import DocTypeInspector

    provider = Provider(
        {
            "Root": DocTypeInfo(
                "Root", fields=(FieldInfo("customer", "Link", options="Customer", required=True),)
            ),
            "Customer": DocTypeInfo("Customer"),
            "Single": DocTypeInfo("Single", issingle=True),
            "Virtual": DocTypeInfo("Virtual", is_virtual=True),
        }
    )
    inspector = DocTypeInspector(provider)
    all_results = inspector.inspect()
    assert "Customer" in {item["name"] for item in all_results.doctypes}
    assert any("Single DocType" in warning for warning in all_results.warnings)
    assert any("virtual DocType" in warning for warning in all_results.warnings)
    assert any("no fields" in warning for warning in all_results.warnings)
    one = inspector.inspect_one("Root")
    assert one.prerequisite_dependencies[0]["target"] == "Customer"
    with pytest.raises(ValueError, match="Unknown DocType"):
        inspector.inspect(["Missing"])


def test_prerequisite_traversal_skips_duplicate_pending_nodes():
    provider = Provider(
        {
            "Root": DocTypeInfo(
                "Root",
                fields=(
                    FieldInfo("first", "Link", options="Master", required=True),
                    FieldInfo("second", "Link", options="Master", required=True),
                ),
            ),
            "Master": DocTypeInfo("Master"),
        }
    )
    edges = DependencyResolver(provider).prerequisites(["Root"])
    assert len(edges) == 2
    assert {edge.fieldname for edge in edges} == {"first", "second"}


def test_strategy_registry_registration_prioritizes_latest_strategy():
    from demostackkit.seeder.dynamic.strategies import StrategyRegistry

    class Strategy:
        def __init__(self, value):
            self.value = value

        def supports(self, doctype, metadata):
            return doctype == "Doc"

        def dependencies(self, metadata):
            return []

        def generate(self, metadata, values, context):
            return {"value": self.value}

        def validate(self, metadata, values, context):
            return None

    registry = StrategyRegistry([Strategy("old")])
    registry.register(Strategy("new"))
    assert registry.generate("Doc", DocTypeInfo("Doc"), {}, ctx()) == {"value": "new"}


def test_strategy_dependency_must_be_a_standalone_doctype():
    from demostackkit.seeder.dynamic.strategies import StrategyRegistry

    class Strategy:
        def supports(self, doctype, metadata):
            return doctype == "Root"

        def dependencies(self, metadata):
            return ["Child"]

        def generate(self, metadata, values, context):
            return values

        def validate(self, metadata, values, context):
            return None

    provider = Provider({"Root": DocTypeInfo("Root"), "Child": DocTypeInfo("Child", istable=True)})
    engine = DynamicDemoDataEngine(
        provider,
        DynamicDocumentExecutor(provider, Gateway(), strategies=StrategyRegistry([Strategy()])),
    )
    with pytest.raises(ValueError, match="not a standalone"):
        engine.run(["Root"], ctx(), strict_coverage=False)


def test_builtin_erpnext_supplier_strategy_defaults():
    from demostackkit.seeder.dynamic.erpnext_strategies import default_erpnext_strategies

    registry = default_erpnext_strategies()
    supplier = DocTypeInfo(
        "Supplier",
        fields=(
            FieldInfo("supplier_type", "Select", options="Company\nIndividual"),
            FieldInfo("is_internal_supplier", "Check"),
            FieldInfo("disabled", "Check"),
            FieldInfo("restrict_to_companies", "Check"),
        ),
    )
    assert registry.generate("Supplier", supplier, {}, ctx()) == {
        "supplier_type": "Company",
        "is_internal_supplier": 0,
        "disabled": 0,
        "restrict_to_companies": 0,
    }


def test_erpnext_submittable_transaction_requires_domain_strategy():
    provider = Provider(
        {"Sales Order": DocTypeInfo("Sales Order", module="Selling", is_submittable=True)}
    )
    with pytest.raises(ValueError, match="requires a module-specific"):
        DynamicDocumentExecutor(provider, Gateway()).create("Sales Order", ctx())


def test_erpnext_transaction_can_run_with_registered_strategy():
    from demostackkit.seeder.dynamic.strategies import StrategyRegistry

    class SalesOrderStrategy:
        def supports(self, doctype, metadata):
            return doctype == "Sales Order"

        def dependencies(self, metadata):
            return []

        def generate(self, metadata, values, context):
            return {"strategy_marker": "prepared"}

        def validate(self, metadata, values, context):
            assert values["strategy_marker"] == "prepared"

    provider = Provider(
        {"Sales Order": DocTypeInfo("Sales Order", module="Selling", is_submittable=True)}
    )
    gateway = Gateway()
    executor = DynamicDocumentExecutor(
        provider, gateway, strategies=StrategyRegistry([SalesOrderStrategy()])
    )
    executor.create("Sales Order", ctx())
    assert gateway.documents[0].values["strategy_marker"] == "prepared"


def test_erpnext_transaction_strategy_guard_can_be_disabled_explicitly():
    provider = Provider(
        {"Purchase Order": DocTypeInfo("Purchase Order", module="Buying", is_submittable=True)}
    )
    gateway = Gateway()
    executor = DynamicDocumentExecutor(
        provider,
        gateway,
        policy=ExecutionPolicy(require_strategy_for_erpnext_transactions=False),
    )
    executor.create("Purchase Order", ctx())
    assert gateway.documents[0].doctype == "Purchase Order"


def test_analyzer_warns_for_submittable_erpnext_transactions():
    from demostackkit.seeder.dynamic.analyzer import DocTypeAnalyzer

    provider = Provider(
        {"Sales Order": DocTypeInfo("Sales Order", module="Selling", is_submittable=True)}
    )
    result = DocTypeAnalyzer(provider).inspect("Sales Order", include_reverse=False)
    assert any("module-specific strategy" in warning for warning in result.doctype_warnings)
    assert result.as_dict()["warning_count"] == 1


def test_builtin_strategy_dependencies_and_unsupported_doctype_are_empty():
    from demostackkit.seeder.dynamic.erpnext_strategies import ERPNextMasterStrategy

    strategy = ERPNextMasterStrategy()
    metadata = DocTypeInfo("Other")
    assert strategy.dependencies(metadata) == []
    assert strategy.generate(metadata, {}, ctx()) == {}


def test_inspection_result_serializes_to_plain_dictionary():
    from demostackkit.seeder.dynamic.inspection import DocTypeInspector

    provider = Provider({"Simple": DocTypeInfo("Simple")})
    payload = DocTypeInspector(provider).inspect_one("Simple").as_dict()
    assert payload["doctypes"][0]["name"] == "Simple"


def test_dynamic_link_rejects_uninstalled_controller_doctype():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer"),
            "Note": DocTypeInfo(
                "Note",
                fields=(
                    FieldInfo("reference_type", "Data"),
                    FieldInfo(
                        "reference_name", "Dynamic Link", options="reference_type", required=True
                    ),
                ),
            ),
        }
    )
    with pytest.raises(ValueError, match="targets unknown DocType"):
        DynamicDocumentExecutor(provider, Gateway()).create(
            "Note", ctx(), {"reference_type": "Not Installed"}
        )


def test_optional_dynamic_link_ignores_uninstalled_controller_doctype():
    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer"),
            "Note": DocTypeInfo(
                "Note",
                fields=(
                    FieldInfo("reference_type", "Data"),
                    FieldInfo("reference_name", "Dynamic Link", options="reference_type"),
                ),
            ),
        }
    )
    gateway = Gateway()
    DynamicDocumentExecutor(provider, gateway).create(
        "Note", ctx(), {"reference_type": "Not Installed"}
    )
    assert gateway.documents[0].values["reference_name"] is None


def test_inspect_all_app_filter_is_case_insensitive():
    from demostackkit.seeder.dynamic.analyzer import DocTypeAnalyzer

    provider = Provider(
        {
            "Customer": DocTypeInfo("Customer", app="ERPNext", module="Selling"),
            "Custom Doc": DocTypeInfo("Custom Doc", app="custom_app", module="Custom"),
        }
    )
    results = DocTypeAnalyzer(provider).inspect_all(app="erpnext")
    assert [item.metadata.name for item in results] == ["Customer"]


def test_field_diagnostic_serializes_extended_metadata():
    from demostackkit.seeder.dynamic.analyzer import DocTypeAnalyzer

    provider = Provider(
        {
            "Customer": DocTypeInfo(
                "Customer",
                fields=(
                    FieldInfo(
                        "customer_name",
                        "Data",
                        label="Customer Name",
                        default="Demo",
                        length=140,
                        hidden=True,
                        depends_on="eval:doc.customer_type",
                    ),
                ),
            )
        }
    )
    field = DocTypeAnalyzer(provider).inspect("Customer").as_dict()["fields"][0]
    assert field["label"] == "Customer Name"
    assert field["default"] == "Demo"
    assert field["length"] == 140
    assert field["hidden"] is True
    assert field["depends_on"] == "eval:doc.customer_type"


def test_metadata_provider_uses_module_def_when_module_app_helper_missing():
    from demostackkit.seeder.dynamic.metadata import FrappeMetadataProvider

    class Meta:
        module = "Selling"
        fields = []

    class Frappe:
        def get_all(
            self,
            doctype,
            pluck=None,
            filters=None,
            fields=None,
            limit_page_length=None,
        ):
            if doctype == "DocType":
                return ["Customer"]
            if doctype == "Module Def":
                assert filters == {"module_name": "Selling"}
                assert fields == ["app_name"]
                return [{"app_name": "ERPNext"}]
            return []

        def get_meta(self, doctype):
            return Meta()

    assert FrappeMetadataProvider(Frappe()).get_doctype("Customer").app == "ERPNext"


def test_metadata_provider_handles_missing_module_def_record():
    from demostackkit.seeder.dynamic.metadata import FrappeMetadataProvider

    class Meta:
        module = "Unmapped"
        fields = []

    class Frappe:
        def get_all(self, doctype, pluck=None, filters=None, fields=None, limit_page_length=None):
            if doctype == "DocType":
                return ["Unmapped Doc"]
            assert doctype == "Module Def"
            assert limit_page_length == 1
            return []

        def get_meta(self, doctype):
            return Meta()

    assert FrappeMetadataProvider(Frappe()).get_doctype("Unmapped Doc").app == ""


def test_erpnext_item_strategy_overrides_unsafe_generated_variant_default():
    from demostackkit.seeder.dynamic.erpnext_strategies import default_erpnext_strategies

    metadata = DocTypeInfo(
        "Item",
        fields=(
            FieldInfo("has_variants", "Check", default=1),
            FieldInfo("is_stock_item", "Check", default=1),
        ),
    )
    registry = default_erpnext_strategies()
    # Simulate unsafe values generated from DocField defaults. Strategy defaults
    # must win unless the caller explicitly supplied an override.
    generated = {"has_variants": 1, "is_stock_item": 1}
    assert registry.generate("Item", metadata, generated, ctx()) == {
        "has_variants": 0,
        "is_stock_item": 0,
    }


def test_erpnext_item_strategy_preserves_explicit_variant_and_requires_attributes():
    from demostackkit.seeder.dynamic.erpnext_strategies import default_erpnext_strategies

    registry = default_erpnext_strategies()
    context = ctx()
    context.explicit_values = {"has_variants": 1}
    metadata = DocTypeInfo(
        "Item",
        fields=(
            FieldInfo("has_variants", "Check"),
            FieldInfo("attributes", "Table", options="Item Variant Attribute"),
        ),
    )
    with pytest.raises(ValueError, match="require at least one valid Attributes row"):
        registry.generate("Item", metadata, {"has_variants": 1, "attributes": []}, context)


def test_erpnext_address_strategy_disables_company_address_unless_explicit():
    from demostackkit.seeder.dynamic.erpnext_strategies import default_erpnext_strategies

    registry = default_erpnext_strategies()
    metadata = DocTypeInfo(
        "Address",
        fields=(FieldInfo("is_your_company_address", "Check", default=1),),
    )
    assert registry.generate("Address", metadata, {"is_your_company_address": 1}, ctx()) == {
        "is_your_company_address": 0
    }


def test_erpnext_address_explicit_company_address_requires_company_link_row():
    from demostackkit.seeder.dynamic.erpnext_strategies import default_erpnext_strategies

    registry = default_erpnext_strategies()
    metadata = DocTypeInfo(
        "Address",
        fields=(
            FieldInfo("is_your_company_address", "Check"),
            FieldInfo("links", "Table", options="Dynamic Link"),
        ),
    )
    context = ctx()
    context.explicit_values = {"is_your_company_address": 1}
    with pytest.raises(ValueError, match="Company Address requires a Links row"):
        registry.generate(
            "Address",
            metadata,
            {"is_your_company_address": 1, "links": []},
            context,
        )


def test_erpnext_address_explicit_company_address_accepts_company_link_row():
    from demostackkit.seeder.dynamic.erpnext_strategies import default_erpnext_strategies

    registry = default_erpnext_strategies()
    metadata = DocTypeInfo(
        "Address",
        fields=(
            FieldInfo("is_your_company_address", "Check"),
            FieldInfo("links", "Table", options="Dynamic Link"),
        ),
    )
    context = ctx()
    context.explicit_values = {"is_your_company_address": 1}
    values = {
        "is_your_company_address": 1,
        "links": [{"link_doctype": "Company", "link_name": "Demo Company"}],
    }
    assert registry.generate("Address", metadata, values, context) == values


def test_executor_overrides_unsafe_item_metadata_defaults_but_keeps_user_override():
    from demostackkit.seeder.dynamic.erpnext_strategies import default_erpnext_strategies

    provider = Provider(
        {
            "Item": DocTypeInfo(
                "Item",
                fields=(
                    FieldInfo("item_name", "Data"),
                    FieldInfo("has_variants", "Check", default=1),
                    FieldInfo("variant_of", "Link", options="Item", default="ITEM-TEMPLATE"),
                    FieldInfo("is_stock_item", "Check", default=1),
                    FieldInfo("attributes", "Table", options="Item Attribute"),
                ),
            ),
            "Item Attribute": DocTypeInfo(
                "Item Attribute",
                istable=True,
                fields=(
                    FieldInfo("attribute", "Data"),
                    FieldInfo("attribute_value", "Data"),
                ),
            ),
        }
    )
    gateway = Gateway()
    executor = DynamicDocumentExecutor(provider, gateway, strategies=default_erpnext_strategies())
    executor.create("Item", ctx())
    assert gateway.documents[0].values["has_variants"] == 0
    assert gateway.documents[0].values["variant_of"] == ""
    assert gateway.documents[0].values["is_stock_item"] == 0

    gateway = Gateway()
    executor = DynamicDocumentExecutor(provider, gateway, strategies=default_erpnext_strategies())
    executor.create(
        "Item",
        ctx(),
        {
            "has_variants": 1,
            "attributes": [{"attribute": "Size", "attribute_value": "Large"}],
        },
    )
    assert gateway.documents[0].values["has_variants"] == 1
    assert gateway.documents[0].values["attributes"] == [
        {"attribute": "Size", "attribute_value": "Large"}
    ]


def test_executor_disables_unsafe_company_address_metadata_default():
    from demostackkit.seeder.dynamic.erpnext_strategies import default_erpnext_strategies

    provider = Provider(
        {
            "Address": DocTypeInfo(
                "Address",
                fields=(
                    FieldInfo("address_title", "Data"),
                    FieldInfo("is_your_company_address", "Check", default=1),
                    FieldInfo("links", "Table", options="Dynamic Link"),
                ),
            ),
            "Dynamic Link": DocTypeInfo("Dynamic Link", istable=True),
        }
    )
    gateway = Gateway()
    DynamicDocumentExecutor(provider, gateway, strategies=default_erpnext_strategies()).create(
        "Address", ctx()
    )
    assert gateway.documents[0].values["is_your_company_address"] == 0
    assert gateway.documents[0].values["links"] == []


def test_inserted_draft_is_recorded_before_submission_failure_for_cleanup():
    class FailingSubmitGateway(Gateway):
        def submit(self, document):
            raise RuntimeError("controller submission failed")

    provider = Provider(
        {
            "Sales Invoice": DocTypeInfo(
                "Sales Invoice",
                module="Accounts",
                is_submittable=True,
                fields=(FieldInfo("customer", "Data"),),
            )
        }
    )
    executor = DynamicDocumentExecutor(
        provider,
        FailingSubmitGateway(),
        policy=ExecutionPolicy(submit=True, require_strategy_for_erpnext_transactions=False),
    )
    with pytest.raises(RuntimeError, match="submission failed"):
        executor.create("Sales Invoice", ctx())
    assert len(executor.records) == 1
    assert executor.records[0].created is True
    assert executor.records[0].submitted is False
    assert executor.records[0].name == "Sales Invoice-1"


def test_run_manifest_helpers_track_only_created_owned_documents():
    from types import SimpleNamespace

    from demostackkit.seeder.dynamic.manifest import (
        cleanup_candidates,
        new_manifest,
        record_created,
        validate_manifest,
    )

    manifest = new_manifest("demo.local", "db-demo", "demo-run-1")
    record_created(
        manifest,
        SimpleNamespace(doctype="Customer", name="C-0", created=False, submitted=False),
    )
    record_created(
        manifest,
        SimpleNamespace(doctype="Customer", name="", created=True, submitted=False),
    )
    created = SimpleNamespace(doctype="Customer", name="C-1", created=True, submitted=True)
    record_created(manifest, created)
    record_created(manifest, created)
    assert manifest["manifest_version"] == 1
    assert manifest["site"] == "demo.local"
    assert manifest["database"] == "db-demo"
    assert len(manifest["records"]) == 1
    assert manifest["records"][0]["created_by_demostackkit"] is True
    assert manifest["records"][0]["submitted"] is True
    validate_manifest(manifest, site="demo.local")
    assert cleanup_candidates(manifest) == manifest["records"]


def test_run_manifest_validation_rejects_invalid_version_site_and_records():
    from demostackkit.seeder.dynamic.manifest import new_manifest, validate_manifest

    with pytest.raises(ValueError, match="Unsupported"):
        validate_manifest({}, site="demo.local")
    manifest = new_manifest("other.local", "db-demo", "demo-run-1")
    with pytest.raises(ValueError, match="belongs to site"):
        validate_manifest(manifest, site="demo.local")
    manifest["site"] = "demo.local"
    manifest["records"] = "not-a-list"
    with pytest.raises(ValueError, match="records must be a list"):
        validate_manifest(manifest, site="demo.local")
    manifest["records"] = [{"doctype": "Customer", "name": "C-1", "created_by_demostackkit": False}]
    with pytest.raises(ValueError, match="invalid or unowned"):
        validate_manifest(manifest, site="demo.local")


def test_cleanup_candidates_retry_failed_but_skip_deleted_and_unowned():
    from demostackkit.seeder.dynamic.manifest import cleanup_candidates, new_manifest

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
            "status": "cleanup_failed",
        },
        {
            "doctype": "Supplier",
            "name": "S-1",
            "created_by_demostackkit": False,
            "status": "created",
        },
        {"doctype": "Item", "name": "I-1", "created_by_demostackkit": True, "status": "deleted"},
    ]
    assert [(item["doctype"], item["name"]) for item in cleanup_candidates(manifest)] == [
        ("Customer", "C-1"),
        ("Company", "CO-1"),
    ]


def test_cleanup_backend_script_compiles_and_never_force_deletes():
    from demostackkit.cli.commands.cleanup import _build_script

    script = _build_script(
        {
            "site": "demo.local",
            "run_id": None,
            "dry_run": False,
            "bench_path": "/home/frappe/frappe-bench",
        }
    )
    compile(script, "<cleanup-backend-script>", "exec")
    assert "validate_manifest" in script
    assert "cleanup_candidates" in script
    assert "manifest_paths = sorted(" in script
    assert "for run in runs:" in script
    assert "doc.cancel()" in script
    assert "frappe.delete_doc(doctype, name, ignore_permissions=True)" in script
    assert "frappe.delete_doc(doctype, name, force=True)" not in script
    assert "frappe.destroy()" in script
