"""Real Frappe integration test for dynamic seeding and run-scoped cleanup."""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest
import yaml

pytestmark = pytest.mark.integration

SITE = os.environ.get("DSK_SITE", "demostackkit-integration.localhost")
CONTAINER = os.environ.get("DSK_CONTAINER", "demostackkit-backend-1")
BENCH_PATH = os.environ.get("DSK_BENCH_PATH", "/home/frappe/frappe-bench")
LAUNCH_CONFIG = Path("tests/integration/launch.yaml")
TEST_DOCTYPE = "DSK Integration Record"


def _run(command: list[str], *, timeout: int = 3000) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)
    assert result.returncode == 0, (
        f"Command failed ({result.returncode}): {' '.join(command)}\n"
        f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
    )
    return result


def _frappe_json(expression: str) -> object:
    script = f"""
import json, frappe
frappe.init(site={SITE!r}, sites_path={BENCH_PATH!r} + "/sites")
frappe.connect()
try:
    value = {expression}
    frappe.db.commit()
    print("DSK_RESULT=" + json.dumps(value, default=str))
finally:
    frappe.destroy()
"""
    result = _run(
        [
            "docker",
            "exec",
            CONTAINER,
            f"{BENCH_PATH}/env/bin/python",
            "-c",
            script,
        ]
    )
    marker = next(line for line in result.stdout.splitlines() if line.startswith("DSK_RESULT="))
    return json.loads(marker.removeprefix("DSK_RESULT="))


def _manifest(run_id: str) -> dict:
    path = f"{BENCH_PATH}/sites/{SITE}/private/files/demostackkit/manifests/{run_id}.json"
    result = _run(["docker", "exec", CONTAINER, "cat", path])
    return json.loads(result.stdout)


def _create_test_doctype() -> None:
    """Create a minimal custom DocType; metadata comes from the live Frappe site."""
    fields = [
        {
            "fieldname": "title",
            "label": "Title",
            "fieldtype": "Data",
            "reqd": 1,
            "in_list_view": 1,
        },
        {"fieldname": "description", "label": "Description", "fieldtype": "Small Text"},
        {
            "fieldname": "status",
            "label": "Status",
            "fieldtype": "Select",
            "options": "Open\nIn Progress\nClosed",
            "default": "Open",
        },
    ]
    expression = (
        "frappe.get_doc({"
        "'doctype': 'DocType', 'name': "
        + repr(TEST_DOCTYPE)
        + ", 'module': 'Custom', 'custom': 1, 'autoname': 'hash', "
        + "'fields': "
        + repr(fields)
        + ", 'permissions': [{'role': 'System Manager', 'read': 1, 'write': 1, "
        + "'create': 1, 'delete': 1}]"
        + "}).insert(ignore_permissions=True).name"
    )
    assert _frappe_json(expression) == TEST_DOCTYPE


def _delete_test_doctype() -> None:
    _frappe_json(
        "frappe.delete_doc('DocType', "
        + repr(TEST_DOCTYPE)
        + ", force=True, ignore_permissions=True)"
    )


def _seed(config_path: Path, description: str) -> str:
    result = _run(
        [
            "demostackkit",
            "seed-dynamic",
            "--config",
            str(config_path),
            "--site",
            SITE,
            "--container",
            CONTAINER,
            "--bench-path",
            BENCH_PATH,
        ],
        timeout=900,
    )
    match = re.search(r"DemoStackKit run ID:\s*(demo-[a-f0-9]+)", result.stdout)
    assert match, f"Seed command did not report a run ID:\n{result.stdout}"
    generated = _frappe_json(
        "frappe.db.get_value("
        + repr(TEST_DOCTYPE)
        + ", {'description': "
        + repr(description)
        + "}, 'name')"
    )
    assert generated, f"Seeded document was not persisted. Output:\n{result.stdout}"
    return match.group(1)


def test_seed_and_cleanup_delete_only_demostackkit_documents(tmp_path: Path) -> None:
    if os.environ.get("DSK_INTEGRATION") != "1":
        pytest.skip("Set DSK_INTEGRATION=1 to run against an ephemeral ERPNext site")

    launch_run_id = os.environ.get("DSK_LAUNCH_RUN_ID", "")
    if not launch_run_id:
        launch = _run(
            [
                "demostackkit",
                "launch",
                "--config",
                str(LAUNCH_CONFIG),
                "--seed",
                "2027",
            ],
            timeout=3000,
        )
        launch_match = re.search(r"DemoStackKit run ID:\s*(demo-[a-f0-9]+)", launch.stdout)
        assert launch_match, f"launch did not report its generation run:\\n{launch.stdout}"
        launch_run_id = launch_match.group(1)
    launch_manifest = _manifest(launch_run_id)
    expected_roots = {
        "Customer",
        "Supplier",
        "Supplier Group",
        "Item",
        "Opportunity",
        "Quotation",
        "Sales Order",
        "Purchase Order",
        "Delivery Note",
        "Purchase Receipt",
        "Warehouse",
        "Project",
        "Manufacturer",
        "Mode of Payment",
        "Operation",
        "Workstation",
        "BOM",
        "Work Order",
        "Job Card",
        "Quality Inspection",
    }
    assert (
        _frappe_json(
            "frappe.db.get_single_value('Manufacturing Settings', "
            "'enable_operations_and_job_cards')"
        )
        == 1
    )
    created_roots = {record["doctype"] for record in launch_manifest["records"]}
    root_names = {
        doctype: {
            record["name"] for record in launch_manifest["records"] if record["doctype"] == doctype
        }
        for doctype in expected_roots
    }
    assert expected_roots.issubset(created_roots), (
        f"Missing generated roots: {sorted(expected_roots - created_roots)}"
    )
    assert _frappe_json(
        "all(not frappe.db.get_value('Item', name, 'retain_sample') "
        "for name in " + repr(sorted(root_names["Item"])) + ")"
    )
    supplier_group_links = _frappe_json(
        "[(doc.name, doc.supplier_group) for name in "
        + repr(sorted(root_names["Supplier"]))
        + " for doc in [frappe.get_doc('Supplier', name)]]"
    )
    assert len(supplier_group_links) == 50
    assert all(group in root_names["Supplier Group"] for _, group in supplier_group_links)
    assert all(len(root_names[doctype]) == 50 for doctype in expected_roots), (
        "Every scenario DocType must have 50 unique records: "
        + repr({doctype: len(names) for doctype, names in root_names.items()})
    )
    for record in launch_manifest["records"]:
        assert record["created_by_demostackkit"] is True
        assert _frappe_json(
            "frappe.db.exists(" + repr(record["doctype"]) + ", " + repr(record["name"]) + ")"
        )

    bom_names = [
        record["name"] for record in launch_manifest["records"] if record["doctype"] == "BOM"
    ]
    bom_rows = _frappe_json(
        "[(doc.item, doc.company, doc.currency, doc.docstatus, "
        "doc.process_loss_qty, doc.process_loss_percentage, "
        "[(row.item_code, row.qty, row.uom, row.stock_qty, row.conversion_factor, row.stock_uom) for row in doc.items], "
        "[(row.operation, row.time_in_mins) for row in doc.operations]) "
        "for name in " + repr(bom_names) + " for doc in [frappe.get_doc('BOM', name)]]"
    )
    assert bom_rows and all(
        item in root_names["Item"]
        and company
        and currency == "INR"
        and docstatus == 1
        and process_loss_qty == 0
        and process_loss_percentage == 0
        and items
        and all(
            code in root_names["Item"]
            and qty > 0
            and uom == "Nos"
            and float(stock_qty).is_integer()
            and conversion_factor == 1
            and stock_uom == "Nos"
            for code, qty, uom, stock_qty, conversion_factor, stock_uom in items
        )
        and operations
        and all(
            operation in root_names["Operation"] and minutes > 0
            for operation, minutes in operations
        )
        for item, company, currency, docstatus, process_loss_qty, process_loss_percentage, items, operations in bom_rows
    )

    work_order_names = [
        record["name"] for record in launch_manifest["records"] if record["doctype"] == "Work Order"
    ]
    work_order_rows = _frappe_json(
        "[(doc.production_item, doc.bom_no, doc.company, doc.qty, doc.docstatus) "
        "for name in "
        + repr(work_order_names)
        + " for doc in [frappe.get_doc('Work Order', name)]]"
    )
    assert work_order_rows and all(
        item in root_names["Item"]
        and bom in root_names["BOM"]
        and company
        and qty > 0
        and docstatus == 0
        for item, bom, company, qty, docstatus in work_order_rows
    )

    job_card_names = [
        record["name"] for record in launch_manifest["records"] if record["doctype"] == "Job Card"
    ]
    job_card_rows = _frappe_json(
        "[(doc.work_order, doc.workstation, doc.operation, doc.company, doc.docstatus) "
        "for name in " + repr(job_card_names) + " for doc in [frappe.get_doc('Job Card', name)]]"
    )
    assert job_card_rows and all(
        work_order in root_names["Work Order"]
        and workstation in root_names["Workstation"]
        and operation in root_names["Operation"]
        and company
        and docstatus == 0
        for work_order, workstation, operation, company, docstatus in job_card_rows
    )

    quality_names = [
        record["name"]
        for record in launch_manifest["records"]
        if record["doctype"] == "Quality Inspection"
    ]
    quality_rows = _frappe_json(
        "[(doc.reference_type, doc.reference_name, doc.item_code, "
        "doc.sample_size, doc.docstatus) "
        "for name in "
        + repr(quality_names)
        + " for doc in [frappe.get_doc('Quality Inspection', name)]]"
    )
    assert quality_rows and all(
        reference_type == "Purchase Receipt"
        and reference_name in root_names["Purchase Receipt"]
        and item in root_names["Item"]
        and sample_size > 0
        and docstatus == 0
        for reference_type, reference_name, item, sample_size, docstatus in quality_rows
    )
    assert len({row[1] for row in quality_rows}) == 50

    opportunity_names = [
        record["name"]
        for record in launch_manifest["records"]
        if record["doctype"] == "Opportunity"
    ]
    opportunity_parties = _frappe_json(
        "[(doc.opportunity_from, doc.party_name) "
        "for name in "
        + repr(opportunity_names)
        + " for doc in [frappe.get_doc('Opportunity', name)]]"
    )
    assert opportunity_parties and all(
        doctype == "Customer" and party_name in root_names["Customer"]
        for doctype, party_name in opportunity_parties
    )

    quotation_names = [
        record["name"] for record in launch_manifest["records"] if record["doctype"] == "Quotation"
    ]
    quotation_rows = _frappe_json(
        "[(doc.docstatus, doc.party_name, doc.company, "
        "[(row.item_code, row.qty, row.uom) for row in doc.items]) "
        "for name in " + repr(quotation_names) + " for doc in [frappe.get_doc('Quotation', name)]]"
    )
    assert quotation_rows and all(
        docstatus == 0
        and party_name in root_names["Customer"]
        and company
        and items
        and all(code in root_names["Item"] and qty > 0 and uom == "Nos" for code, qty, uom in items)
        for docstatus, party_name, company, items in quotation_rows
    )

    delivery_note_names = [
        record["name"]
        for record in launch_manifest["records"]
        if record["doctype"] == "Delivery Note"
    ]
    purchase_receipt_names = [
        record["name"]
        for record in launch_manifest["records"]
        if record["doctype"] == "Purchase Receipt"
    ]
    delivery_note_rows = _frappe_json(
        "[(doc.docstatus, doc.customer, doc.company, "
        "[(row.item_code, row.qty, row.uom, row.warehouse) for row in doc.items]) "
        "for name in "
        + repr(delivery_note_names)
        + " for doc in [frappe.get_doc('Delivery Note', name)]]"
    )
    purchase_receipt_rows = _frappe_json(
        "[(doc.docstatus, doc.supplier, doc.company, "
        "[(row.item_code, row.received_qty, row.uom, row.warehouse) for row in doc.items]) "
        "for name in "
        + repr(purchase_receipt_names)
        + " for doc in [frappe.get_doc('Purchase Receipt', name)]]"
    )
    assert delivery_note_rows and all(
        docstatus == 0
        and customer in root_names["Customer"]
        and company
        and items
        and all(
            code in root_names["Item"] and qty > 0 and uom == "Nos" and warehouse
            for code, qty, uom, warehouse in items
        )
        for docstatus, customer, company, items in delivery_note_rows
    )
    assert purchase_receipt_rows and all(
        docstatus == 0
        and supplier in root_names["Supplier"]
        and company
        and items
        and all(
            code in root_names["Item"] and qty > 0 and uom == "Nos" and warehouse
            for code, qty, uom, warehouse in items
        )
        for docstatus, supplier, company, items in purchase_receipt_rows
    )

    sales_order_names = [
        record["name"]
        for record in launch_manifest["records"]
        if record["doctype"] == "Sales Order"
    ]
    purchase_order_names = [
        record["name"]
        for record in launch_manifest["records"]
        if record["doctype"] == "Purchase Order"
    ]
    sales_rows = _frappe_json(
        "[(doc.docstatus, doc.customer, doc.company, doc.from_date, doc.to_date, "
        "[(row.item_code, row.qty, row.uom) for row in doc.items]) "
        "for name in "
        + repr(sales_order_names)
        + " for doc in [frappe.get_doc('Sales Order', name)]]"
    )
    purchase_rows = _frappe_json(
        "[(doc.docstatus, doc.supplier, doc.company, doc.from_date, doc.to_date, "
        "[(row.item_code, row.qty, row.uom) for row in doc.items]) "
        "for name in "
        + repr(purchase_order_names)
        + " for doc in [frappe.get_doc('Purchase Order', name)]]"
    )
    assert sales_rows and all(
        docstatus == 0
        and customer in root_names["Customer"]
        and company
        and from_date
        and to_date
        and to_date >= from_date
        and items
        and all(code in root_names["Item"] and qty > 0 and uom == "Nos" for code, qty, uom in items)
        for docstatus, customer, company, from_date, to_date, items in sales_rows
    )
    assert purchase_rows and all(
        docstatus == 0
        and supplier in root_names["Supplier"]
        and company
        and from_date
        and to_date
        and to_date >= from_date
        and items
        and all(code in root_names["Item"] and qty > 0 and uom == "Nos" for code, qty, uom in items)
        for docstatus, supplier, company, from_date, to_date, items in purchase_rows
    )

    _create_test_doctype()

    # Exercise the generic app-driven path: no scenario and no explicit DocType
    # list. The custom test DocType belongs to Frappe's Custom module.
    app_description = "DSK app-driven integration record"
    app_config = {
        "apps": ["frappe"],
        "modules": ["Custom"],
        "records_per_doctype": 1,
        "doctype_overrides": {
            TEST_DOCTYPE: {
                "title": "App-driven integration record",
                "description": app_description,
                "status": "Open",
            }
        },
    }
    app_config_path = tmp_path / "app-driven.yaml"
    app_config_path.write_text(yaml.safe_dump(app_config), encoding="utf-8")
    app_run_id = _seed(app_config_path, app_description)

    sentinel_description = "DSK integration sentinel - must survive cleanup"
    sentinel_name = _frappe_json(
        "frappe.get_doc({'doctype': 'ToDo', 'description': "
        + repr(sentinel_description)
        + ", 'status': 'Open'}).insert(ignore_permissions=True).name"
    )

    descriptions = [
        "DSK integration generated record A",
        "DSK integration generated record B",
    ]
    run_ids: list[str] = [launch_run_id, app_run_id]
    for index, description in enumerate(descriptions):
        config = {
            "doc_types": {TEST_DOCTYPE: 1},
            "doctype_overrides": {
                TEST_DOCTYPE: {
                    "title": f"Integration record {index}",
                    "description": description,
                    "status": "Open",
                }
            },
        }
        config_path = tmp_path / f"dynamic-{index}.yaml"
        config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
        run_ids.append(_seed(config_path, description))

    for description in descriptions:
        assert _frappe_json(
            "frappe.db.get_value("
            + repr(TEST_DOCTYPE)
            + ", {'description': "
            + repr(description)
            + "}, 'name')"
        )

    preview = _run(
        [
            "demostackkit",
            "cleanup",
            "--site",
            SITE,
            "--container",
            CONTAINER,
            "--bench-path",
            BENCH_PATH,
        ]
    )
    preview_match = re.search(r'"candidate_count":\s*(\d+)', preview.stdout)
    assert preview_match and int(preview_match.group(1)) >= len(expected_roots) + 2
    assert '"preserves_existing_records": true' in preview.stdout

    _run(
        [
            "demostackkit",
            "cleanup",
            "--site",
            SITE,
            "--container",
            CONTAINER,
            "--bench-path",
            BENCH_PATH,
            "--execute",
            "--yes",
        ],
        timeout=900,
    )

    for description in descriptions:
        assert (
            _frappe_json(
                "frappe.db.get_value("
                + repr(TEST_DOCTYPE)
                + ", {'description': "
                + repr(description)
                + "}, 'name')"
            )
            is None
        )

    assert (
        _frappe_json(
            "frappe.db.get_value('ToDo', {'name': " + repr(sentinel_name) + "}, 'description')"
        )
        == sentinel_description
    )

    for run_id in run_ids:
        payload = _manifest(run_id)
        assert payload["status"] == "cleaned"
        assert all(record["status"] == "deleted" for record in payload["records"])
        for record in payload["records"]:
            assert not _frappe_json(
                "frappe.db.exists(" + repr(record["doctype"]) + ", " + repr(record["name"]) + ")"
            )

    second_cleanup = _run(
        [
            "demostackkit",
            "cleanup",
            "--site",
            SITE,
            "--container",
            CONTAINER,
            "--bench-path",
            BENCH_PATH,
            "--execute",
            "--yes",
        ]
    )
    assert '"deleted_count": 0' in second_cleanup.stdout
    assert '"failed_count": 0' in second_cleanup.stdout

    _delete_test_doctype()
