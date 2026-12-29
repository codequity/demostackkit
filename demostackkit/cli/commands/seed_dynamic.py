"""CLI entry point for metadata-driven Frappe demo data generation."""
from __future__ import annotations

import json
import subprocess
from typing import Annotated

import typer
from rich.console import Console

console = Console()


def seed_dynamic(
    industry: Annotated[str, typer.Argument(help="Industry slug, e.g. food_processing")],
    site: Annotated[str, typer.Option("--site", help="Frappe site name")],
    scenario: Annotated[str, typer.Option("--scenario", help="Generation scenario")] = "demo",
    all_doctypes: Annotated[bool, typer.Option("--all-doctypes", help="Use all standalone installed DocTypes")] = False,
    records_per_doctype: Annotated[int, typer.Option("--records-per-doctype", min=1, max=100)] = 1,
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Only discover and print the dependency plan")] = False,
    submit: Annotated[bool, typer.Option("--submit", help="Submit submittable docs; may post stock/accounting ledgers")] = False,
    seed: Annotated[int, typer.Option("--seed", help="Deterministic random seed")] = 2027,
    container: Annotated[str, typer.Option("--container", help="Backend Docker container")] = "demostackkit-backend-1",
    bench_path: Annotated[str, typer.Option("--bench-path", help="Bench path inside container")] = "/home/frappe/frappe-bench",
) -> None:
    """Generate documents dynamically from installed Frappe DocType metadata."""
    if not industry.strip() or not site.strip():
        raise typer.BadParameter("industry and --site must be non-empty")
    options = {
        "industry": industry, "site": site, "scenario": scenario,
        "all_doctypes": all_doctypes, "records_per_doctype": records_per_doctype,
        "dry_run": dry_run, "submit": submit, "seed": seed, "bench_path": bench_path,
    }
    script = _build_script(options)
    command = ["docker", "exec", "-i", container, f"{bench_path}/env/bin/python", "-c", script]
    console.print(f"[bold cyan]Dynamic seeding[/bold cyan] {site} · {industry} · {scenario}")
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=False, timeout=1800)
    except (OSError, subprocess.TimeoutExpired) as exc:
        console.print(f"[red]Dynamic seeding could not run: {exc}[/red]")
        raise typer.Exit(1) from exc
    if result.stdout:
        console.print(result.stdout.rstrip())
    if result.returncode:
        if result.stderr:
            console.print(f"[red]{result.stderr.rstrip()}[/red]")
        raise typer.Exit(result.returncode)


def _build_script(options: dict[str, object]) -> str:
    """Return a Python program to execute in the Frappe backend container."""
    encoded = json.dumps(options)
    return f"""
import json, random, frappe
opts = json.loads({encoded!r})
frappe.init(site=opts["site"], sites_path=opts["bench_path"] + "/sites")
frappe.connect()
try:
    from demostackkit.seeder.dynamic import (
        DynamicDemoDataEngine, DynamicDocumentExecutor, DocTypeDiscovery,
        ExecutionPolicy, FrappeDocumentGateway, FrappeMetadataProvider, GenerationContext,
    )
    provider = FrappeMetadataProvider(frappe)
    installed = provider.list_doctypes()
    if opts["all_doctypes"]:
        roots = [n for n in installed if not (
            provider.get_doctype(n).istable or provider.get_doctype(n).issingle
            or provider.get_doctype(n).is_virtual
        )]
    else:
        roots = [n for n in ("Customer", "Supplier", "Item") if n in installed]
    if not roots:
        raise RuntimeError("No eligible root DocTypes found")
    if opts["dry_run"]:
        plan = DocTypeDiscovery(provider).discover(roots)
        print(json.dumps({{"mode":"dry-run","roots":roots,
            "planned_groups":plan.plan.ordered_groups,
            "discovered_doctypes":plan.doctypes}}, default=str, indent=2))
    else:
        executor = DynamicDocumentExecutor(
            provider, FrappeDocumentGateway(frappe),
            policy=ExecutionPolicy(submit=opts["submit"]),
        )
        engine = DynamicDemoDataEngine(provider, executor)
        reports = []
        for i in range(opts["records_per_doctype"]):
            context = GenerationContext(
                rng=random.Random(opts["seed"] + i),
                industry=opts["industry"], scenario=opts["scenario"],
            )
            result = engine.run(roots, context, strict_coverage=False)
            reports.append(result.coverage.as_dict())
        print(json.dumps({{"mode":"seed","roots":roots,"runs":len(reports),
            "reports":reports}}, default=str, indent=2))
finally:
    frappe.destroy()
"""


if __name__ == "__main__":
    seed_dynamic()
