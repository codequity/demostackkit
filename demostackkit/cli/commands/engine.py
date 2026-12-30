"""Metadata-driven dynamic engine CLI commands."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="Inspect DocTypes and manage dynamic seeding manifests.")
console = Console()


def _client(industry: str):
    from demostackkit.core.discovery import IndustryRegistry
    from demostackkit.erpnext.bench import BenchClient

    root = Path(__file__).resolve().parents[3] / "industries"
    config = IndustryRegistry.from_root(root).get(industry)
    return config, BenchClient(container="demostackkit-backend-1", site=config.site.name)


@app.command("inspect")
def inspect_doctype(
    industry: Annotated[str, typer.Argument(help="Industry slug")],
    doctype: Annotated[str, typer.Argument(help="ERPNext DocType name")],
) -> None:
    """Print the installed DocType schema as JSON."""
    from demostackkit.seeder.schema import SchemaInspector

    _, client = _client(industry)
    schema = SchemaInspector(client).inspect(doctype)
    console.print_json(json.dumps(schema.to_dict(), default=str))


@app.command("plan")
def dependency_plan(
    industry: Annotated[str, typer.Argument(help="Industry slug")],
    doctypes: Annotated[list[str], typer.Argument(help="DocTypes to analyse")],
) -> None:
    """Print master-first dependency order for selected DocTypes."""
    from demostackkit.seeder.dependencies import DependencyAnalyzer
    from demostackkit.seeder.schema import SchemaInspector

    _, client = _client(industry)
    schemas = SchemaInspector(client).inspect_many(doctypes)
    plan = DependencyAnalyzer().analyze(schemas.values())
    table = Table(title="Dynamic DocType Dependency Plan")
    table.add_column("Order", justify="right")
    table.add_column("DocType")
    table.add_column("Depends on")
    for index, name in enumerate(plan.order, 1):
        table.add_row(str(index), name, ", ".join(plan.dependencies[name]) or "—")
    console.print(table)
    for name, values in plan.external_dependencies.items():
        if values:
            console.print(f"[yellow]{name} requires external masters: {', '.join(values)}[/yellow]")


@app.command("cleanup")
def cleanup_manifest(
    manifest_path: Annotated[Path, typer.Argument(help="Seed manifest JSON path")],
    execute: Annotated[
        bool, typer.Option("--execute", help="Actually delete tracked documents; default is dry-run")
    ] = False,
) -> None:
    """Preview or delete documents recorded in a seed manifest."""
    from demostackkit.erpnext.bench import BenchClient
    from demostackkit.seeder.manifest import ManifestCleaner, SeedManifest

    manifest = SeedManifest.load(manifest_path)
    client = BenchClient(container="demostackkit-backend-1", site=manifest.site)
    output = ManifestCleaner(client).cleanup(manifest, dry_run=not execute)
    for line in output:
        console.print(line)
