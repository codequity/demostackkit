"""Create a generic ERPNext site and seed it from one DocType-count config."""

from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path
from typing import Annotated, Any

import typer
import yaml
from rich.console import Console

console = Console()


def load_launch_config(path: Path) -> dict[str, Any]:
    """Load the generic site/company/DocType configuration."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise typer.BadParameter(f"Cannot read config {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise typer.BadParameter("Config must be a YAML mapping")
    site = raw.get("site")
    company = raw.get("company")
    doc_types = raw.get("doc_types")
    if not isinstance(site, dict) or not isinstance(site.get("name"), str) or not site["name"].strip():
        raise typer.BadParameter("Config requires site.name")
    if not isinstance(company, dict) or not isinstance(company.get("name"), str):
        raise typer.BadParameter("Config requires company.name")
    if not isinstance(company.get("abbr"), str) or not company["abbr"].strip():
        raise typer.BadParameter("Config requires company.abbr")
    if not isinstance(doc_types, dict) or not doc_types:
        raise typer.BadParameter("Config requires a non-empty doc_types mapping")
    for name, count in doc_types.items():
        if not isinstance(name, str) or not name.strip():
            raise typer.BadParameter("DocType names must be non-empty strings")
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise typer.BadParameter(f"Count for {name!r} must be a positive integer")
    site["name"] = site["name"].strip()
    if not site["name"].endswith(".localhost") or site["name"] == ".localhost":
        raise typer.BadParameter("site.name must end in .localhost for the bundled Traefik router")
    company.setdefault("currency", "INR")
    company.setdefault("country", "India")
    company.setdefault("fiscal_year_start", "04-01")
    site.setdefault("timezone", "Asia/Kolkata")
    site.setdefault("admin_password", "admin")
    if not isinstance(site["admin_password"], str) or not site["admin_password"]:
        raise typer.BadParameter("site.admin_password must be a non-empty string")
    return raw


def launch(
    config: Annotated[
        Path, typer.Option("--config", "-c", exists=True, dir_okay=False, readable=True)
    ],
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Validate config and show requested counts only")
    ] = False,
    submit: Annotated[
        bool, typer.Option("--submit", help="Submit submittable documents; may post ledgers")
    ] = False,
    seed: Annotated[int, typer.Option("--seed", help="Deterministic random seed")] = 2027,
) -> None:
    """Start ERPNext, create the configured site, and seed configured DocTypes."""
    from demostackkit.core.discovery import get_industries_root
    from demostackkit.docker.compose_runner import ComposeRunner

    settings = load_launch_config(config)
    site = settings["site"]["name"]
    company = settings["company"]
    counts = settings["doc_types"]

    console.print(f"[bold cyan]DemoStackKit launch[/bold cyan] site={site}")
    console.print(f"  Company: {company['name']}")
    for doctype, count in counts.items():
        console.print(f"  {doctype}: {count}")
    if dry_run:
        console.print("[yellow]Dry-run: no containers, site, or documents were created.[/yellow]")
        return

    repo_root = get_industries_root().parent
    infra = repo_root / "infra"
    env_file = infra / ".env"
    if not env_file.exists():
        example = infra / ".env.example"
        if not example.exists():
            raise typer.BadParameter(f"Missing Docker environment file: {env_file}")
        shutil.copy(example, env_file)
        console.print("[dim]Created infra/.env from infra/.env.example[/dim]")
    _set_env_value(env_file, "SITE_ADMIN_PASSWORD", settings["site"]["admin_password"])

    runner = ComposeRunner(compose_file=infra / "docker-compose.yml", env_file=env_file)
    console.print("[bold]Starting ERPNext services...[/bold]")
    runner.up(profile=None, detach=True)
    _wait_for_backend("demostackkit-backend-1", timeout_seconds=600)

    # Reuse the existing Frappe site/setup-wizard mechanics, but do not load an
    # industry package or invoke any legacy industry seeder.
    from demostackkit.cli.commands.up import (
        _create_site_if_needed,
        _ensure_print_host_name,
        _reload_frappe_services,
    )
    from demostackkit.core.config import IndustryConfig
    from demostackkit.erpnext.bench import BenchClient

    slug = site.removesuffix(".localhost")
    generic_config = IndustryConfig.model_validate({
        "name": company["name"],
        "slug": slug,
        "company": {
            "name": company["name"],
            "abbr": company["abbr"],
            "currency": company.get("currency", "INR"),
            "country": company.get("country", "India"),
            "fiscal_year_start": company.get("fiscal_year_start", "04-01"),
        },
        "site": {
            "name": site,
            "admin_password": settings["site"]["admin_password"],
            "timezone": settings["site"]["timezone"],
        },
        "required_apps": ["frappe", "erpnext"],
    })
    created = _create_site_if_needed(generic_config, repo_root)
    if created:
        _reload_frappe_services(runner)
    bench = BenchClient(container="demostackkit-backend-1", site=site)
    _ensure_print_host_name(bench)
    bench.migrate()

    from demostackkit.cli.commands.seed_dynamic import seed_dynamic

    seed_dynamic(
        config=config,
        site=site,
        dry_run=False,
        submit=submit,
        seed=seed,
        container="demostackkit-backend-1",
        bench_path="/home/frappe/frappe-bench",
    )
    console.print("\n[bold green]ERPNext demo site is ready.[/bold green]")
    console.print(f"  URL: http://{site}")
    console.print(f"  Login: Administrator / {settings['site']['admin_password']}")


def _set_env_value(path: Path, key: str, value: str) -> None:
    """Set one key in the Compose env file without disturbing other settings."""
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    replacement = f"{key}={value}"
    found = False
    updated: list[str] = []
    for line in lines:
        if line.strip().startswith(f"{key}="):
            if not found:
                updated.append(replacement)
                found = True
        else:
            updated.append(line)
    if not found:
        updated.append(replacement)
    path.write_text("\n".join(updated) + "\n", encoding="utf-8")


def _wait_for_backend(container: str, timeout_seconds: int) -> None:
    """Wait for the Compose backend healthcheck, failing with a useful message."""
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        result = subprocess.run(
            ["docker", "inspect", "--format={{.State.Health.Status}}", container],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if result.returncode == 0 and result.stdout.strip() == "healthy":
            return
        time.sleep(5)
    console.print(f"[red]ERPNext backend did not become healthy within {timeout_seconds}s.[/red]")
    raise typer.Exit(1)
