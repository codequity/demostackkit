"""Unit tests for site readiness and industry-neutral bootstrap in up.py."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, call, patch

from demostackkit.cli.commands.up import (
    _create_site_if_needed,
    _fetch_extra_apps,
    _resolve_extra_app_entry,
)
from demostackkit.core.config import AppEntry


def test_resolve_extra_app_entry_maps_hrms_for_v16() -> None:
    hrms = AppEntry(name="hrms", source="frappe", branch="version-15")
    helpdesk = AppEntry(name="helpdesk", source="frappe", branch="v1.28.0")
    telephony = AppEntry(name="telephony", source="frappe")

    assert _resolve_extra_app_entry(hrms, "v16.61.0").branch == "version-16"
    assert _resolve_extra_app_entry(hrms, "v16").branch == "version-16"
    assert _resolve_extra_app_entry(hrms, "v15").branch == "version-15"
    assert _resolve_extra_app_entry(helpdesk, "v16.61.0").branch == "v1.28.0"
    assert _resolve_extra_app_entry(telephony, "v16.61.0").branch is None


def test_fetch_extra_apps_refetches_on_branch_mismatch() -> None:
    from demostackkit.core.config import CompanyConfig, IndustryConfig, SiteConfig
    from demostackkit.erpnext.bench import BenchClient

    config = IndustryConfig(
        name="Test",
        slug="test",
        company=CompanyConfig(name="Test Co", abbr="TC"),
        site=SiteConfig(name="test.localhost"),
        extra_apps=[AppEntry(name="hrms", source="frappe", branch="version-15")],
    )
    bench = MagicMock(spec=BenchClient)
    bench.app_exists_in_bench.return_value = True
    bench.app_branch.return_value = "version-15"

    fetched = _fetch_extra_apps(config, bench, active_version="v16.61.0")

    assert fetched is True
    bench.get_app.assert_called_once()
    called_entry = bench.get_app.call_args[0][0]
    assert called_entry.branch == "version-16"


def test_create_site_uses_benchclient_and_checks_database_tls(tmp_path: Path) -> None:
    from demostackkit.core.config import CompanyConfig, SiteBootstrapConfig, SiteConfig
    from demostackkit.erpnext.bench import BenchClient

    (tmp_path / "infra").mkdir()
    (tmp_path / "infra" / ".env").write_text(
        "DB_ROOT_PASSWORD=erpnext\nSITE_ADMIN_PASSWORD=admin\n", encoding="utf-8"
    )
    config = SiteBootstrapConfig(
        company=CompanyConfig(name="Test Co", abbr="TC"),
        site=SiteConfig(name="test.localhost"),
    )
    bench = MagicMock(spec=BenchClient)
    bench.site_config_exists.return_value = False

    with patch("demostackkit.erpnext.bench.BenchClient", return_value=bench):
        created = _create_site_if_needed(config, tmp_path)

    assert created is True
    bench.verify_database_client_tls.assert_called_once()
    bench.new_site.assert_called_once_with(
        admin_password="admin",
        db_root_password="erpnext",
        install_apps=["erpnext"],
    )
    bench.run_shell.assert_called_once()
    assert "setup_complete" in bench.run_shell.call_args.args[0]


def test_existing_site_skips_creation_when_setup_is_complete(tmp_path: Path) -> None:
    from demostackkit.core.config import CompanyConfig, SiteBootstrapConfig, SiteConfig
    from demostackkit.erpnext.bench import BenchClient

    (tmp_path / "infra").mkdir()
    (tmp_path / "infra" / ".env").write_text("SITE_ADMIN_PASSWORD=admin\n", encoding="utf-8")
    config = SiteBootstrapConfig(
        company=CompanyConfig(name="Test Co", abbr="TC"),
        site=SiteConfig(name="test.localhost"),
    )
    bench = MagicMock(spec=BenchClient)
    bench.site_config_exists.return_value = True
    bench.execute.return_value = "All Item Groups"

    with patch("demostackkit.erpnext.bench.BenchClient", return_value=bench):
        created = _create_site_if_needed(config, tmp_path)

    assert created is False
    bench.verify_database_client_tls.assert_not_called()
    bench.new_site.assert_not_called()


def test_partial_site_is_dropped_only_after_tls_preflight(tmp_path: Path) -> None:
    from demostackkit.core.config import CompanyConfig, SiteBootstrapConfig, SiteConfig
    from demostackkit.erpnext.bench import BenchClient

    (tmp_path / "infra").mkdir()
    (tmp_path / "infra" / ".env").write_text("", encoding="utf-8")
    config = SiteBootstrapConfig(
        company=CompanyConfig(name="Test Co", abbr="TC"),
        site=SiteConfig(name="test.localhost"),
    )
    bench = MagicMock(spec=BenchClient)
    bench.site_config_exists.return_value = True
    bench.execute.return_value = None

    with patch("demostackkit.erpnext.bench.BenchClient", return_value=bench):
        created = _create_site_if_needed(config, tmp_path)

    assert created is True
    assert bench.method_calls.index(call.verify_database_client_tls()) < bench.method_calls.index(
        call.drop_site("erpnext")
    )
    bench.drop_site.assert_called_once_with("erpnext")
    bench.new_site.assert_called_once()
