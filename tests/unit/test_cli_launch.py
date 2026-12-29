from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from demostackkit.cli.app import app
from demostackkit.cli.commands.launch import load_launch_config


def _write_config(path: Path, *, site: str = "demo.localhost") -> Path:
    path.write_text(
        "site:\n  name: " + site + "\n"
        "  timezone: Asia/Kolkata\n  admin_password: admin\n"
        "company:\n  name: Demo Company\n  abbr: DCO\n"
        "doc_types:\n  Customer: 5\n  Item: 10\n",
        encoding="utf-8",
    )
    return path


def test_load_launch_config_applies_generic_defaults(tmp_path: Path) -> None:
    config = load_launch_config(_write_config(tmp_path / "demo.yaml"))
    assert config["site"]["name"] == "demo.localhost"
    assert config["company"]["currency"] == "INR"
    assert config["company"]["country"] == "India"
    assert config["doc_types"] == {"Customer": 5, "Item": 10}


@pytest.mark.parametrize(
    "body",
    [
        "company:\n  name: Demo\n  abbr: D\ndoc_types:\n  Customer: 1\n",
        "site:\n  name: demo.localhost\ncompany:\n  name: Demo\n  abbr: D\ndoc_types:\n  Customer: 0\n",
        "site:\n  name: demo.localhost\ncompany:\n  name: Demo\n  abbr: D\ndoc_types: {}\n",
    ],
)
def test_load_launch_config_rejects_incomplete_or_invalid_config(
    tmp_path: Path, body: str
) -> None:
    path = tmp_path / "bad.yaml"
    path.write_text(body, encoding="utf-8")
    with pytest.raises(Exception):
        load_launch_config(path)


def test_launch_dry_run_does_not_start_docker(tmp_path: Path) -> None:
    config = _write_config(tmp_path / "demo.yaml")
    result = CliRunner().invoke(app, ["launch", "--config", str(config), "--dry-run"])
    assert result.exit_code == 0, result.output
    assert "demo.localhost" in result.output
    assert "Customer: 5" in result.output
    assert "no containers" in result.output


def test_site_bootstrap_config_is_industry_neutral() -> None:
    from demostackkit.core.config import CompanyConfig, SiteBootstrapConfig, SiteConfig

    config = SiteBootstrapConfig(
        company=CompanyConfig(name="Demo Company", abbr="DCO"),
        site=SiteConfig(name="demo.localhost"),
    )
    assert config.site.name == "demo.localhost"
    assert config.required_apps == ["frappe", "erpnext"]
    assert not hasattr(config, "slug")
