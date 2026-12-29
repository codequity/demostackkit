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
CONTAINER = os.environ.get("DSK_CONTAINER", "demostackkit-it-backend-1")
BENCH_PATH = os.environ.get("DSK_BENCH_PATH", "/home/frappe/frappe-bench")


def _run(command: list[str], *, timeout: int = 900) -> subprocess.CompletedProcess[str]:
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
        "frappe.db.get_value('ToDo', {'description': " + repr(description) + "}, 'name')"
    )
    assert generated, f"Seeded ToDo was not persisted. Output:\n{result.stdout}"
    return match.group(1)


def test_seed_and_cleanup_delete_only_demostackkit_documents(tmp_path: Path) -> None:
    if os.environ.get("DSK_INTEGRATION") != "1":
        pytest.skip("Set DSK_INTEGRATION=1 to run against an ephemeral ERPNext site")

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
    run_ids: list[str] = []
    for index, description in enumerate(descriptions):
        config = {
            "doc_types": {"ToDo": 1},
            "doctype_overrides": {"ToDo": {"description": description, "status": "Open"}},
        }
        config_path = tmp_path / f"dynamic-{index}.yaml"
        config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
        run_ids.append(_seed(config_path, description))

    for description in descriptions:
        assert _frappe_json(
            "frappe.db.get_value('ToDo', {'description': " + repr(description) + "}, 'name')"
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
    assert '"candidate_count": 2' in preview.stdout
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
                "frappe.db.get_value('ToDo', {'description': " + repr(description) + "}, 'name')"
            )
            is None
        )

    assert (
        _frappe_json(
            "frappe.db.get_value('ToDo', {'name': " + repr(sentinel_name) + "}, 'description')"
        )
        == sentinel_description
    )

    manifest_dir = f"{BENCH_PATH}/sites/{SITE}/private/files/demostackkit/manifests"
    for run_id in run_ids:
        manifest = _run(
            ["docker", "exec", CONTAINER, "cat", f"{manifest_dir}/{run_id}.json"]
        )
        payload = json.loads(manifest.stdout)
        assert payload["status"] == "cleaned"
        assert all(record["status"] == "deleted" for record in payload["records"])
