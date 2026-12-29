from __future__ import annotations

from subprocess import CompletedProcess

import pytest
from typer.testing import CliRunner

from demostackkit.cli.app import app
from demostackkit.cli.commands import seed_dynamic as command


def test_build_script_contains_site_and_safe_non_submit_default() -> None:
    script = command._build_script({
        "industry": "food_processing",
        "site": "food-processing.local",
        "scenario": "procurement_and_production",
        "all_doctypes": True,
        "records_per_doctype": 5,
        "dry_run": False,
        "submit": False,
        "seed": 2027,
        "bench_path": "/home/frappe/frappe-bench",
    })
    assert 'site=opts["site"]' in script
    assert 'ExecutionPolicy(submit=opts["submit"])' in script
    assert '"records_per_doctype": 5' in script


def test_cli_invokes_backend_docker_command(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def fake_run(args: list[str], **kwargs: object) -> CompletedProcess[str]:
        calls.append(args)
        return CompletedProcess(args, 0, stdout='{"mode":"dry-run"}', stderr="")

    monkeypatch.setattr(command.subprocess, "run", fake_run)
    result = CliRunner().invoke(app, [
        "seed-dynamic", "food_processing",
        "--site", "food-processing.local",
        "--scenario", "procurement_and_production",
        "--all-doctypes",
        "--records-per-doctype", "5",
        "--dry-run",
    ])
    assert result.exit_code == 0, result.output
    assert calls and calls[0][:4] == [
        "docker", "exec", "-i", "demostackkit-backend-1"
    ]
    assert "food-processing.local" in calls[0][-1]
    assert "dry-run" in result.output


def test_cli_returns_backend_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(args: list[str], **kwargs: object) -> CompletedProcess[str]:
        return CompletedProcess(args, 2, stdout="", stderr="Frappe site not found")

    monkeypatch.setattr(command.subprocess, "run", fake_run)
    result = CliRunner().invoke(app, [
        "seed-dynamic", "food_processing", "--site", "missing.local"
    ])
    assert result.exit_code == 2
    assert "Frappe site not found" in result.output
