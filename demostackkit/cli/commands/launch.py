"""Create a generic ERPNext site and seed it from one DocType-count config."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Annotated, Any

import typer
import yaml
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)

from demostackkit.cli.console import console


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
    apps = raw.get("apps")
    if (
        not isinstance(site, dict)
        or not isinstance(site.get("name"), str)
        or not site["name"].strip()
    ):
        raise typer.BadParameter("Config requires site.name")
    if not isinstance(company, dict) or not isinstance(company.get("name"), str):
        raise typer.BadParameter("Config requires company.name")
    if not isinstance(company.get("abbr"), str) or not company["abbr"].strip():
        raise typer.BadParameter("Config requires company.abbr")
    if doc_types is not None:
        if not isinstance(doc_types, dict) or not doc_types:
            raise typer.BadParameter("doc_types must be a non-empty mapping when supplied")
        for name, count in doc_types.items():
            if not isinstance(name, str) or not name.strip():
                raise typer.BadParameter("DocType names must be non-empty strings")
            if isinstance(count, bool) or not isinstance(count, int) or count < 1:
                raise typer.BadParameter(f"Count for {name!r} must be a positive integer")
    elif (
        not isinstance(apps, list)
        or not apps
        or any(not isinstance(app, str) or not app.strip() for app in apps)
    ):
        raise typer.BadParameter("Config requires either doc_types or a non-empty apps list")
    if apps is not None:
        if (
            not isinstance(apps, list)
            or not apps
            or any(not isinstance(app, str) or not app.strip() for app in apps)
        ):
            raise typer.BadParameter("apps must be a non-empty list of Frappe app names")
        scenario = raw.get("scenario")
        if scenario is not None and (not isinstance(scenario, str) or not scenario.strip()):
            raise typer.BadParameter("scenario must be a non-empty string when supplied")
        modules = raw.get("modules", [])
        if not isinstance(modules, list) or any(
            not isinstance(module, str) or not module.strip() for module in modules
        ):
            raise typer.BadParameter("modules must be a list of non-empty module names")
        count = raw.get("records_per_doctype", 50)
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise typer.BadParameter("records_per_doctype must be a positive integer")
    submit_doctypes = raw.get("submit_doctypes", [])
    if not isinstance(submit_doctypes, list) or any(
        not isinstance(name, str) or not name.strip() for name in submit_doctypes
    ):
        raise typer.BadParameter("submit_doctypes must be a list of DocType names")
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
    from demostackkit.core.discovery import get_repo_root
    from demostackkit.docker.compose_runner import ComposeRunner

    settings = load_launch_config(config)
    site = settings["site"]["name"]
    company = settings["company"]
    console.print(f"[bold cyan]DemoStackKit launch[/bold cyan] site={site}")
    console.print(f"  Company: {company['name']}")
    if settings.get("apps"):
        console.print(f"  Apps: {', '.join(settings['apps'])}")
        if settings.get("scenario"):
            console.print(f"  Scenario preset: {settings['scenario']}")
        if settings.get("modules"):
            console.print(f"  Modules: {', '.join(settings['modules'])}")
        console.print(f"  Records per DocType: {settings.get('records_per_doctype', 50)}")
    else:
        for doctype, count in settings["doc_types"].items():
            console.print(f"  {doctype}: {count}")
    if dry_run:
        console.print("[yellow]Dry-run: no containers, site, or documents were created.[/yellow]")
        return

    repo_root = get_repo_root()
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

    # Reuse the existing Frappe site/setup-wizard mechanics, but do not load an
    # industry package or invoke any legacy industry seeder.
    from demostackkit.cli.commands.seed_dynamic import seed_dynamic
    from demostackkit.cli.commands.up import (
        PRINT_HOST_NAME,
        _create_site_if_needed,
        _reload_frappe_services,
        _wait_for_backend,
    )
    from demostackkit.core.config import CompanyConfig, SiteBootstrapConfig, SiteConfig
    from demostackkit.erpnext.bench import BenchClient

    generic_config = SiteBootstrapConfig(
        company=CompanyConfig(
            name=company["name"],
            abbr=company["abbr"],
            currency=company.get("currency", "INR"),
            country=company.get("country", "India"),
            fiscal_year_start=company.get("fiscal_year_start", "04-01"),
        ),
        site=SiteConfig(
            name=site,
            admin_password=settings["site"]["admin_password"],
            timezone=settings["site"]["timezone"],
        ),
        required_apps=["frappe", *(settings.get("apps") or ["erpnext"])],
    )

    stages = [
        "Starting Docker Compose infrastructure",
        "Waiting for ERPNext backend health",
        "Creating or validating the ERPNext site",
        "Reloading Frappe services when required",
        "Configuring site and applying migrations",
        "Generating dynamic DocType demo data",
    ]
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        TimeElapsedColumn(),
        console=console,
        transient=False,
    ) as progress:
        task = progress.add_task("Preparing launch...", total=len(stages))

        progress.update(task, description=f"[cyan]1/6[/cyan] {stages[0]}")
        runner.up(profile=None, detach=True)
        progress.advance(task)

        progress.update(task, description=f"[cyan]2/6[/cyan] {stages[1]}")
        _wait_for_backend(runner, timeout_seconds=600)
        progress.advance(task)

        progress.update(task, description=f"[cyan]3/6[/cyan] {stages[2]}")
        created = _create_site_if_needed(generic_config, repo_root)
        progress.advance(task)

        progress.update(task, description=f"[cyan]4/6[/cyan] {stages[3]}")
        if created:
            _reload_frappe_services(runner)
        progress.advance(task)

        progress.update(task, description=f"[cyan]5/6[/cyan] {stages[4]}")
        bench = BenchClient(container="demostackkit-backend-1", site=site)
        bench.set_config("host_name", PRINT_HOST_NAME)
        bench.migrate()
        progress.advance(task)

        progress.update(task, description=f"[cyan]6/6[/cyan] {stages[5]}")
        seed_dynamic(
            config=config,
            site=site,
            dry_run=False,
            submit=submit,
            seed=seed,
            container="demostackkit-backend-1",
            bench_path="/home/frappe/frappe-bench",
        )
        progress.advance(task)
        progress.update(task, description="[bold green]Launch completed successfully[/bold green]")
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
