"""Read-only inspection commands for installed Frappe DocTypes."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Annotated

import typer

from demostackkit.cli.console import console

app = typer.Typer(
    name="inspect",
    help="Inspect installed Frappe DocTypes and their metadata relationships.",
    no_args_is_help=True,
)


def _backend_script(
    site: str,
    bench_path: str,
    operation: str,
    doctype: str = "",
    app_name: str = "",
    include_reverse: bool = True,
) -> str:
    options = json.dumps(
        {
            "site": site,
            "bench_path": bench_path,
            "operation": operation,
            "doctype": doctype,
            "app": app_name,
            "include_reverse": include_reverse,
        }
    )
    return f"""
import json, frappe
opts = json.loads({options!r})
frappe.init(site=opts["site"], sites_path=opts["bench_path"] + "/sites")
frappe.connect()
try:
    from demostackkit.seeder.dynamic.analyzer import DocTypeAnalyzer
    from demostackkit.seeder.dynamic.metadata import FrappeMetadataProvider
    analyzer = DocTypeAnalyzer(FrappeMetadataProvider(frappe))
    if opts["operation"] == "doctype":
        payload = analyzer.inspect(
            opts["doctype"], include_reverse=opts["include_reverse"]
        ).as_dict()
    else:
        all_results = analyzer.inspect_all()
        available_apps = sorted({{
            item.metadata.app for item in all_results if item.metadata.app
        }})
        results = tuple(
            item for item in all_results
            if not opts["app"]
            or item.metadata.app.casefold() == opts["app"].casefold()
        )
        serialized = [item.as_dict() for item in results]
        payload = {{
            "count": len(results),
            "app_filter": opts["app"] or None,
            "available_apps": available_apps,
            "doctypes": serialized,
            "warning_count": sum(item["warning_count"] for item in serialized),
        }}
        if opts["app"] and not results:
            payload["app_filter_warning"] = (
                "No DocTypes matched app filter "
                + repr(opts["app"])
                + ". Available app names: "
                + (", ".join(available_apps) or "<none resolved>")
            )
    print(json.dumps(payload, default=str, indent=2))
finally:
    frappe.destroy()
"""


def _run_backend(site: str, script: str, container: str, bench_path: str) -> str:
    package_dir = Path(__file__).resolve().parents[2]
    if not (package_dir / "__init__.py").is_file():
        raise RuntimeError(f"Cannot locate DemostackKit package at {package_dir}")
    stage_dir = "/tmp/demostackkit-inspect-cli"
    try:
        prep = subprocess.run(
            ["docker", "exec", container, "mkdir", "-p", stage_dir],
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        if prep.returncode:
            raise RuntimeError(prep.stderr or "could not prepare backend staging directory")
        copied = subprocess.run(
            ["docker", "cp", str(package_dir), f"{container}:{stage_dir}/"],
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        if copied.returncode:
            raise RuntimeError(copied.stderr or "could not copy DemostackKit package")
        result = subprocess.run(
            [
                "docker",
                "exec",
                "-i",
                "-e",
                f"PYTHONPATH={stage_dir}",
                container,
                f"{bench_path}/env/bin/python",
                "-c",
                script,
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=600,
        )
        if result.returncode:
            raise RuntimeError(result.stderr or result.stdout or "Frappe inspection failed")
        return result.stdout
    finally:
        try:
            subprocess.run(
                ["docker", "exec", container, "rm", "-rf", stage_dir],
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
        except (OSError, subprocess.TimeoutExpired):
            pass


@app.command("doctypes")
def inspect_doctypes(
    site: Annotated[str, typer.Option("--site", help="Frappe site name")],
    app_name: Annotated[str, typer.Option("--app", help="Filter by installed app")] = "",
    container: Annotated[str, typer.Option("--container")] = "demostackkit-backend-1",
    bench_path: Annotated[str, typer.Option("--bench-path")] = "/home/frappe/frappe-bench",
    json_output: Annotated[bool, typer.Option("--json", help="Emit JSON only")] = False,
) -> None:
    """List installed DocTypes, app ownership, categories and metadata warnings."""
    if not site.strip():
        raise typer.BadParameter("--site must be non-empty")
    try:
        output = _run_backend(
            site,
            _backend_script(site, bench_path, "doctypes", app_name=app_name),
            container,
            bench_path,
        )
    except (OSError, subprocess.TimeoutExpired, RuntimeError) as exc:
        console.print(f"[red]DocType inspection failed: {exc}[/red]")
        raise typer.Exit(1) from exc
    if json_output:
        console.print(output.rstrip())
        return
    payload = json.loads(output)
    console.print(f"[bold cyan]Installed DocTypes[/bold cyan] site={site}")
    console.print(f"Count: {payload['count']} | Metadata warnings: {payload['warning_count']}")
    if payload.get("app_filter_warning"):
        console.print(f"[yellow]{payload['app_filter_warning']}[/yellow]")
    for item in payload["doctypes"]:
        warnings = item["warning_count"]
        suffix = f" [yellow]({warnings} warnings)[/yellow]" if warnings else ""
        console.print(
            f"{item['doctype']}  [dim]{item['app']} / {item['module']} / "
            f"{item['category']}[/dim]{suffix}"
        )


@app.command("doctype")
def inspect_doctype(
    doctype: Annotated[str, typer.Argument(help="Exact DocType name")],
    site: Annotated[str, typer.Option("--site", help="Frappe site name")],
    container: Annotated[str, typer.Option("--container")] = "demostackkit-backend-1",
    bench_path: Annotated[str, typer.Option("--bench-path")] = "/home/frappe/frappe-bench",
    include_reverse: Annotated[
        bool,
        typer.Option(
            "--include-reverse/--no-reverse",
            help="Scan reverse Dynamic Link associations",
        ),
    ] = True,
) -> None:
    """Inspect one DocType's fields, constraints, dependencies and associations."""
    if not site.strip():
        raise typer.BadParameter("--site must be non-empty")
    if not doctype.strip():
        raise typer.BadParameter("DocType name must be non-empty")
    try:
        output = _run_backend(
            site,
            _backend_script(
                site,
                bench_path,
                "doctype",
                doctype=doctype,
                include_reverse=include_reverse,
            ),
            container,
            bench_path,
        )
    except (OSError, subprocess.TimeoutExpired, RuntimeError) as exc:
        console.print(f"[red]DocType inspection failed: {exc}[/red]")
        raise typer.Exit(1) from exc
    console.print(output.rstrip())
