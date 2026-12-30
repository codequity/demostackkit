from __future__ import annotations

from pathlib import Path
from subprocess import CompletedProcess

import pytest
from typer.testing import CliRunner

from demostackkit.cli.app import app
from demostackkit.cli.commands import seed_dynamic as command


def test_load_doctype_config_accepts_counts(tmp_path: Path) -> None:
    config = tmp_path / "demo.yaml"
    config.write_text("doc_types:\n  Customer: 30\n  Item: 12\n", encoding="utf-8")
    assert command.load_doctype_config(config) == {"Customer": 30, "Item": 12}


@pytest.mark.parametrize(
    "yaml_text",
    [
        "{}",
        "doc_types: {}",
        "doc_types:\n  Customer: 0\n",
        "doc_types:\n  Customer: many\n",
        "doc_types:\n  Customer: true\n",
    ],
)
def test_load_doctype_config_rejects_invalid_counts(tmp_path: Path, yaml_text: str) -> None:
    config = tmp_path / "bad.yaml"
    config.write_text(yaml_text, encoding="utf-8")
    with pytest.raises(Exception):
        command.load_doctype_config(config)


def test_example_config_is_minimal_app_driven_config() -> None:
    config_path = Path(__file__).resolve().parents[2] / "examples" / "app-demo.yaml"
    import yaml

    payload = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    assert payload["apps"] == ["erpnext"]
    assert "doc_types" not in payload
    assert "scenario" not in payload


def test_load_doctype_overrides_accepts_scalar_and_child_table_values(tmp_path: Path) -> None:
    config = tmp_path / "demo.yaml"
    config.write_text(
        "doc_types:\n  Customer: 1\n"
        "doctype_overrides:\n  Customer:\n"
        "    restrict_to_companies: 0\n"
        "    allowed_companies:\n      - company: Example Company\n",
        encoding="utf-8",
    )
    assert command.load_doctype_overrides(config) == {
        "Customer": {
            "restrict_to_companies": 0,
            "allowed_companies": [{"company": "Example Company"}],
        }
    }


@pytest.mark.parametrize("override_text", ["[]", "Customer: []", "Customer: value"])
def test_load_doctype_overrides_rejects_invalid_shapes(tmp_path: Path, override_text: str) -> None:
    config = tmp_path / "bad.yaml"
    config.write_text(
        f"doc_types:\n  Customer: 1\ndoctype_overrides:\n{override_text}\n",
        encoding="utf-8",
    )
    with pytest.raises(Exception):
        command.load_doctype_overrides(config)


def test_build_script_uses_requested_doctype_counts_and_recursive_executor() -> None:
    script = command._build_script(
        {
            "site": "demo.local",
            "doc_types": {"Customer": 30, "Item": 12},
            "dry_run": False,
            "submit": False,
            "seed": 2027,
            "bench_path": "/home/frappe/frappe-bench",
            "doctype_overrides": {"Customer": {"restrict_to_companies": 0}},
        }
    )
    assert '"Customer": 30' in script
    assert '"Item": 12' in script
    assert "executor.create(doctype, context, configured_values)" in script
    assert "discovery_service = DocTypeDiscovery(provider)" in script
    assert "discovery = discovery_service.discover([doctype])" in script
    # Reverse Dynamic Link tables are optional associations, not dependencies
    # of every document that happens to be referenced by them.
    assert "reverse_dynamic_link_parents" not in script
    assert "reverse_dynamic_link_dependents" not in script
    assert "for edge in reverse" not in script
    assert "industry" not in script
    assert 'opts.get("scenario")' in script


def test_generated_frappe_script_builds_and_compiles_with_summary() -> None:
    script = command._build_script(
        {
            "site": "demo.local",
            "doc_types": {"Customer": 2, "Item": 1},
            "dry_run": False,
            "submit": False,
            "seed": 2027,
            "bench_path": "/home/frappe/frappe-bench",
        }
    )

    # Calling _build_script catches outer f-string interpolation errors (NameError).
    # Compiling the result catches syntax errors in the Python sent to the backend.
    compile(script, "<demostackkit-generated-frappe-script>", "exec")
    assert "GENERATED DOCUMENTS SUMMARY" in script
    assert "Dependencies:" in script
    assert "Documents submitted:" in script
    assert "Overall result:" in script
    assert "frappe.local.site" in script
    assert "frappe.conf.db_name" in script
    assert "Customer/document verification:" in script
    assert "progress_callback=report_document_progress" in script
    assert "[document]" in script


def test_cli_stages_package_and_invokes_backend(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    config = tmp_path / "demo.yaml"
    config.write_text("doc_types:\n  Customer: 30\n", encoding="utf-8")
    calls: list[list[str]] = []
    backend_calls: list[list[str]] = []

    def fake_run(args: list[str], **kwargs: object) -> CompletedProcess[str]:
        calls.append(args)
        return CompletedProcess(args, 0, stdout="", stderr="")

    class FakeProcess:
        def __init__(self, args: list[str], **kwargs: object):
            backend_calls.append(args)
            self.stdout = iter(['{"mode":"dry-run"}\\n'])

        def wait(self, timeout: int | None = None) -> int:
            return 0

    monkeypatch.setattr(command.subprocess, "run", fake_run)
    monkeypatch.setattr(command.subprocess, "Popen", FakeProcess)
    result = CliRunner().invoke(
        app,
        [
            "seed-dynamic",
            "--config",
            str(config),
            "--site",
            "demo.local",
            "--dry-run",
        ],
    )
    assert result.exit_code == 0, result.output
    assert len(calls) == 3
    assert calls[0][:4] == ["docker", "exec", "demostackkit-backend-1", "mkdir"]
    assert calls[1][0:2] == ["docker", "cp"]
    assert calls[2][-3:] == ["rm", "-rf", "/tmp/demostackkit-cli"]
    assert len(backend_calls) == 1
    assert backend_calls[0][:5] == ["docker", "exec", "-i", "-e", "PYTHONPATH=/tmp/demostackkit-cli"]
    assert "demo.local" in backend_calls[0][-1]
    assert "Customer" in backend_calls[0][-1]
    assert "dry-run" in result.output


def test_cli_returns_backend_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    config = tmp_path / "demo.yaml"
    config.write_text("doc_types:\n  Customer: 30\n", encoding="utf-8")

    def fake_run(args: list[str], **kwargs: object) -> CompletedProcess[str]:
        return CompletedProcess(args, 0, stdout="", stderr="")

    class FailedProcess:
        def __init__(self, args: list[str], **kwargs: object):
            self.stdout = iter(["Frappe site not found\\n"])

        def wait(self, timeout: int | None = None) -> int:
            return 2

    monkeypatch.setattr(command.subprocess, "run", fake_run)
    monkeypatch.setattr(command.subprocess, "Popen", FailedProcess)
    result = CliRunner().invoke(
        app,
        [
            "seed-dynamic",
            "--config",
            str(config),
            "--site",
            "missing.local",
        ],
    )
    assert result.exit_code == 2
    assert "Frappe site not found" in result.output


def test_inspect_cli_registers_doctype_subcommands(monkeypatch: pytest.MonkeyPatch) -> None:
    from demostackkit.cli.commands import inspect_doctypes

    calls: list[tuple[str, str]] = []

    def fake_run(site: str, script: str, container: str, bench_path: str) -> str:
        calls.append((site, script))
        return '{"doctype":"Customer","warning_count":0}'

    monkeypatch.setattr(inspect_doctypes, "_run_backend", fake_run)
    result = CliRunner().invoke(
        app,
        ["inspect", "doctype", "Customer", "--site", "demo.local"],
    )
    assert result.exit_code == 0, result.output
    assert '"operation": "doctype"' in calls[0][1]
    assert '"doctype": "Customer"' in calls[0][1]


def test_inspect_doctypes_json_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    from demostackkit.cli.commands import inspect_doctypes

    def fake_run(site: str, script: str, container: str, bench_path: str) -> str:
        return '{"count":1,"warning_count":0,"doctypes":[]}'

    monkeypatch.setattr(inspect_doctypes, "_run_backend", fake_run)
    result = CliRunner().invoke(
        app,
        ["inspect", "doctypes", "--site", "demo.local", "--app", "erpnext", "--json"],
    )
    assert result.exit_code == 0, result.output
    assert '"count":1' in result.output


def test_inspect_backend_script_compiles_and_contains_read_only_analyzer() -> None:
    from demostackkit.cli.commands.inspect_doctypes import _backend_script

    script = _backend_script("demo.local", "/bench", "doctype", doctype="Customer")
    compile(script, "<inspect-doctype-script>", "exec")
    assert "DocTypeAnalyzer" in script
    assert "frappe.destroy()" in script


def test_generated_seed_script_uses_discovery_service_not_discovery_result():
    script = command._build_script(
        {
            "site": "demo.local",
            "doc_types": {"Customer": 1},
            "dry_run": True,
            "submit": False,
            "seed": 2027,
            "bench_path": "/home/frappe/frappe-bench",
        }
    )
    compile(script, "<seed-script>", "exec")
    assert "discovery_service = DocTypeDiscovery(provider)" in script
    assert "discovery_service.resolver.prerequisites([doctype])" in script
    assert "discovery.resolver.prerequisites()" not in script


def test_inspect_script_reports_available_app_names_and_warning_counts():
    from demostackkit.cli.commands.inspect_doctypes import _backend_script

    script = _backend_script("demo.local", "/bench", "doctypes", app_name="erpnext")
    compile(script, "<inspect-script>", "exec")
    assert "all_results = analyzer.inspect_all()" in script
    assert 'item.metadata.app.casefold() == opts["app"].casefold()' in script
    assert '"available_apps": available_apps' in script
    assert 'sum(item["warning_count"] for item in serialized)' in script


def test_seed_script_persists_run_manifest_and_partial_inserted_records():
    script = command._build_script(
        {
            "site": "demo.local",
            "doc_types": {"Customer": 1},
            "dry_run": False,
            "submit": False,
            "seed": 2027,
            "bench_path": "/home/frappe/frappe-bench",
        }
    )
    compile(script, "<seed-manifest-script>", "exec")
    assert "new_manifest" in script
    assert "record_created(manifest, created_record)" in script
    assert "os.replace(temporary_path, manifest_path)" in script
    assert '"created_by_demostackkit"' in script or "record_created" in script
    assert "manifest_path" in script
    assert "persist_manifest()" in script


def test_cleanup_command_is_registered_and_cleanup_script_is_safe():
    from demostackkit.cli.commands.cleanup import _build_script

    result = CliRunner().invoke(app, ["cleanup", "--help"])
    assert result.exit_code == 0, result.output
    assert "Specific DemoStackKit generation" in result.output
    assert "Preview cleanup" in result.output
    script = _build_script(
        {
            "site": "demo.local",
            "run_id": None,
            "dry_run": False,
            "bench_path": "/home/frappe/frappe-bench",
        }
    )
    compile(script, "<cleanup-script>", "exec")
    assert "validate_manifest" in script
    assert "cleanup_candidates" in script
    assert "doc.cancel()" in script
    assert "frappe.delete_doc(doctype, name, ignore_permissions=True)" in script
    assert "force=True" not in script
    assert "frappe.destroy()" in script
    assert "preserves_existing_records" in script
