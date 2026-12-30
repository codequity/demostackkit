"""Generate a requested number of records for configured Frappe DocTypes."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Annotated, Any

import typer
import yaml

from demostackkit.cli.console import console


def _load_yaml(path: Path) -> dict[str, Any]:
    """Read the complete YAML configuration."""
    try:
        payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise typer.BadParameter(f"Cannot read config {path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise typer.BadParameter("Config must be a YAML mapping 'doc_types' section")
    return payload


def load_doctype_config(path: Path) -> dict[str, int]:
    """Load and validate a YAML mapping of DocType names to requested counts."""
    payload = _load_yaml(path)
    raw = payload.get("doc_types", {})
    if not isinstance(raw, dict) or (not raw and not payload.get("apps")):
        raise typer.BadParameter(
            "Configure a non-empty 'doc_types' mapping or a non-empty 'apps' list"
        )

    counts: dict[str, int] = {}
    for name, count in raw.items():
        if not isinstance(name, str) or not name.strip():
            raise typer.BadParameter("DocType names must be non-empty strings")
        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise typer.BadParameter(f"Count for {name!r} must be a positive integer")
        counts[name.strip()] = count
    return counts


def load_doctype_overrides(path: Path) -> dict[str, dict[str, Any]]:
    """Load explicit per-DocType field values, including child-table rows."""
    raw = _load_yaml(path).get("doctype_overrides", {})
    if not isinstance(raw, dict):
        raise typer.BadParameter("'doctype_overrides' must be a mapping of DocType to fields")
    overrides: dict[str, dict[str, Any]] = {}
    for doctype, values in raw.items():
        if not isinstance(doctype, str) or not doctype.strip() or not isinstance(values, dict):
            raise typer.BadParameter(
                "Each doctype_overrides entry must map a non-empty DocType name to a field mapping"
            )
        if any(not isinstance(fieldname, str) or not fieldname.strip() for fieldname in values):
            raise typer.BadParameter(f"Field names under {doctype!r} must be non-empty strings")
        overrides[doctype.strip()] = values
    return overrides


def seed_dynamic(
    config: Annotated[
        Path,
        typer.Option(
            "--config",
            "-c",
            exists=True,
            dir_okay=False,
            readable=True,
            help="YAML config containing apps or explicit DocType counts",
        ),
    ],
    site: Annotated[str, typer.Option("--site", help="Frappe site name")],
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Discover dependencies without creating documents")
    ] = False,
    submit: Annotated[
        bool,
        typer.Option(
            "--submit", help="Submit submittable documents; may post stock/accounting ledgers"
        ),
    ] = False,
    seed: Annotated[int, typer.Option("--seed", help="Deterministic random seed")] = 2027,
    container: Annotated[
        str, typer.Option("--container", help="Backend Docker container")
    ] = "demostackkit-backend-1",
    bench_path: Annotated[
        str, typer.Option("--bench-path", help="Bench path inside container")
    ] = "/home/frappe/frappe-bench",
) -> None:
    """Create configured DocType counts and recursively create their dependencies."""
    if not site.strip():
        raise typer.BadParameter("--site must be non-empty")
    counts = load_doctype_config(config)
    doctype_overrides = load_doctype_overrides(config)
    payload = _load_yaml(config)
    apps = payload.get("apps", [])
    scenario = payload.get("scenario")
    modules = payload.get("modules", [])
    records_per_doctype = payload.get("records_per_doctype", 50)
    submit_doctypes = payload.get("submit_doctypes", [])
    erpnext_settings = payload.get("erpnext_settings", {})
    if not isinstance(erpnext_settings, dict):
        raise typer.BadParameter("'erpnext_settings' must be a mapping")
    if not isinstance(submit_doctypes, list) or any(
        not isinstance(name, str) or not name.strip() for name in submit_doctypes
    ):
        raise typer.BadParameter("'submit_doctypes' must be a list of DocType names")
    if not counts and (not isinstance(apps, list) or not apps):
        raise typer.BadParameter("Configure either doc_types or a non-empty apps list")
    if modules and (
        not isinstance(modules, list)
        or any(not isinstance(module, str) or not module.strip() for module in modules)
    ):
        raise typer.BadParameter("'modules' must be a list of non-empty Frappe module names")
    if apps and (
        not isinstance(apps, list)
        or any(not isinstance(app, str) or not app.strip() for app in apps)
    ):
        raise typer.BadParameter("'apps' must be a list of non-empty Frappe app names")
    if scenario is not None and (not isinstance(scenario, str) or not scenario.strip()):
        raise typer.BadParameter("'scenario' must be a non-empty string when supplied")
    if (
        isinstance(records_per_doctype, bool)
        or not isinstance(records_per_doctype, int)
        or records_per_doctype < 1
    ):
        raise typer.BadParameter("'records_per_doctype' must be a positive integer")
    company = payload.get("company", {})
    options = {
        "site": site,
        "doc_types": counts,
        "apps": apps,
        "scenario": scenario,
        "modules": modules,
        "records_per_doctype": records_per_doctype,
        "submit_doctypes": submit_doctypes,
        "erpnext_settings": erpnext_settings,
        "company_abbr": company.get("abbr", "DEMO") if isinstance(company, dict) else "DEMO",
        "company_name": company.get("name", "") if isinstance(company, dict) else "",
        "doctype_overrides": doctype_overrides,
        "dry_run": dry_run,
        "submit": submit,
        "seed": seed,
        "bench_path": bench_path,
    }
    console.print(f"[bold cyan]Dynamic DocType seeding[/bold cyan] site={site}")
    if apps:
        console.print(f"  Apps: {', '.join(apps)}")
        if scenario:
            console.print(f"  Scenario preset: {scenario}")
        if modules:
            console.print(f"  Modules: {', '.join(modules)}")
        console.print(f"  Records per DocType: {records_per_doctype}")
    else:
        for doctype, count in counts.items():
            console.print(f"  {doctype}: {count}")

    package_dir = Path(__file__).resolve().parents[2]
    if not (package_dir / "__init__.py").is_file():
        console.print(f"[red]Cannot locate DemostackKit package at {package_dir}[/red]")
        raise typer.Exit(1)
    stage_dir = "/tmp/demostackkit-cli"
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
            raise RuntimeError(copied.stderr or "could not copy DemostackKit package into backend")
        command = [
            "docker",
            "exec",
            "-i",
            "-e",
            f"PYTHONPATH={stage_dir}",
            container,
            f"{bench_path}/env/bin/python",
            "-c",
            _build_script(options),
        ]
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        assert process.stdout is not None
        for output_line in process.stdout:
            line = output_line.rstrip()
            if line:
                console.print(line)
        return_code = process.wait(timeout=1800)
    except (OSError, subprocess.TimeoutExpired, RuntimeError) as exc:
        console.print(f"[red]Dynamic seeding could not run: {exc}[/red]")
        raise typer.Exit(1) from exc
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
    if return_code:
        raise typer.Exit(return_code)


def _build_script(options: dict[str, Any]) -> str:
    """Build the connected-Frappe script; roots are counts, links are dependencies."""
    encoded = json.dumps(options)
    return f"""
import json, random, frappe, os, uuid, tempfile
opts = json.loads({encoded!r})
frappe.init(site=opts["site"], sites_path=opts["bench_path"] + "/sites")
frappe.connect()
try:
    from demostackkit.seeder.dynamic import (
        DocTypeAnalyzer, DocTypeDiscovery, DynamicDocumentExecutor, ExecutionPolicy,
        FrappeDocumentGateway, FrappeMetadataProvider, GenerationContext,
        default_erpnext_strategies,
    )
    from demostackkit.seeder.dynamic.manifest import new_manifest, record_created
    from demostackkit.seeder.dynamic.coverage import CoverageReport
    provider = FrappeMetadataProvider(frappe)
    installed = provider.list_doctypes()
    by_lower = {{name.lower(): name for name in installed}}
    requested = {{}}
    scenario_overrides = {{}}
    if opts.get("apps"):
        from demostackkit.seeder.dynamic.scenarios import resolve_app_doctypes
        strategy_registry = default_erpnext_strategies()
        supported_submittable = {{
            info.name
            for info in (provider.get_doctype(name) for name in installed)
            if strategy_registry.resolve(info.name, info) is not None
        }}
        requested, scenario_overrides = resolve_app_doctypes(
            provider,
            opts["apps"],
            opts.get("scenario"),
            opts["records_per_doctype"],
            modules=opts.get("modules") or None,
            supported_submittable=supported_submittable,
        )
    else:
        for configured_name, count in opts["doc_types"].items():
            actual_name = by_lower.get(configured_name.lower())
            if not actual_name:
                raise ValueError("DocType not installed: " + configured_name)
            info = provider.get_doctype(actual_name)
            if info.istable or info.issingle or info.is_virtual:
                raise ValueError("Cannot seed standalone DocType: " + actual_name)
            requested[actual_name] = count
    configured_overrides = dict(scenario_overrides)
    for doctype, values in opts.get("doctype_overrides", {{}}).items():
        configured_overrides.setdefault(doctype, {{}}).update(values)

    def _render_template(value, *, index, last_index, company_abbr, item_role):
        if isinstance(value, str):
            return (value.replace("{{{{index:03d}}}}", f"{{index:03d}}")
                         .replace("{{{{index:04d}}}}", f"{{index:04d}}")
                         .replace("{{{{last_index:03d}}}}", f"{{last_index:03d}}")
                         .replace("{{{{last_index:04d}}}}", f"{{last_index:04d}}")
                         .replace("{{{{company_abbr}}}}", company_abbr)
                         .replace("{{{{item_role}}}}", item_role))
        if isinstance(value, list):
            return [
                _render_template(item, index=index, last_index=last_index,
                                 company_abbr=company_abbr, item_role=item_role)
                for item in value
            ]
        if isinstance(value, dict):
            return {{
                key: _render_template(item, index=index, last_index=last_index,
                                      company_abbr=company_abbr, item_role=item_role)
                for key, item in value.items()
            }}
        return value

    plans = {{}}
    analyzer = DocTypeAnalyzer(provider)
    for doctype in requested:
        discovery_service = DocTypeDiscovery(provider)
        discovery = discovery_service.discover([doctype])
        prerequisite_edges = discovery_service.resolver.prerequisites([doctype])
        execution_plan = discovery_service.planner.build([doctype], prerequisite_edges)
        plans[doctype] = {{
            "discovered_doctypes": [info.name for info in discovery.doctypes],
            "execution_groups": execution_plan.ordered_groups,
            "prerequisites": [
                {{"doctype": edge.target, "field": edge.fieldname}}
                for edge in prerequisite_edges
            ],
            "inspection": analyzer.inspect(doctype, include_reverse=False).as_dict(),
        }}

    if opts["dry_run"]:
        print(json.dumps({{"mode":"dry-run","requested":requested,"plans":plans}},
                         default=str, indent=2))
    else:
        def report_document_progress(record):
            status = "created" if record.created else "reused"
            submitted = " | submitted" if record.submitted else ""
            print(
                "[document] " + record.doctype + " | " + record.name
                + " | " + status + submitted,
                flush=True,
            )

        executor = DynamicDocumentExecutor(
            provider, FrappeDocumentGateway(frappe),
            policy=ExecutionPolicy(
                submit=opts["submit"],
                submit_doctypes=set(opts.get("submit_doctypes", [])),
            ),
            strategies=default_erpnext_strategies(),
            progress_callback=report_document_progress,
        )
        failures = []
        created_roots = {{}}
        coverage_report = CoverageReport()
        coverage_values = {{}}
        run_id = "demo-" + uuid.uuid4().hex[:12]
        manifest_dir = os.path.join(
            opts["bench_path"], "sites", opts["site"], "private", "files",
            "demostackkit", "manifests"
        )
        os.makedirs(manifest_dir, exist_ok=True)
        manifest_path = os.path.join(manifest_dir, run_id + ".json")
        manifest = new_manifest(frappe.local.site, frappe.conf.db_name, run_id)

        def persist_manifest():
            for created_record in executor.records:
                record_created(manifest, created_record)
            fd, temporary_path = tempfile.mkstemp(
                prefix=run_id + ".", suffix=".tmp", dir=manifest_dir
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as manifest_file:
                    json.dump(manifest, manifest_file, indent=2, default=str)
                    manifest_file.flush()
                    os.fsync(manifest_file.fileno())
                os.replace(temporary_path, manifest_path)
            finally:
                if os.path.exists(temporary_path):
                    os.unlink(temporary_path)

        persist_manifest()
        manufacturing_settings = opts.get("erpnext_settings", {{}}).get("manufacturing", {{}})
        if manufacturing_settings:
            if not isinstance(manufacturing_settings, dict):
                raise ValueError("erpnext_settings.manufacturing must be a mapping")
            settings_doc = frappe.get_single("Manufacturing Settings")
            for fieldname, value in manufacturing_settings.items():
                if settings_doc.meta.has_field(fieldname):
                    setattr(settings_doc, fieldname, value)
                else:
                    raise ValueError("Unknown Manufacturing Settings field: " + str(fieldname))
            settings_doc.save(ignore_permissions=True)
            frappe.db.commit()
        # Share names of generated/reused masters across roots so later
        # transactional documents resolve Links to this run's records first.
        reference_cache = {{}}
        for doctype, count in requested.items():
            created_roots[doctype] = []
            for index in range(count):
                try:
                    context = GenerationContext(
                        rng=random.Random(opts["seed"] + index),
                        company=opts.get("company_name", ""),
                        record_index=index,
                        reference_cache=reference_cache,
                    )
                    configured_values = _render_template(
                        configured_overrides.get(doctype, {{}}),
                        index=index + 1,
                        last_index=count,
                        company_abbr=opts.get("company_abbr", "DEMO"),
                        item_role=(
                            "Raw Ingredient" if index + 1 <= count // 2 else "Finished Food Product"
                        ),
                    )
                    record = executor.create(doctype, context, configured_values)
                    coverage_values.setdefault(record.doctype, {{}}).update(record.values)
                    coverage_report.mark_created(record.doctype)
                    if record.created:
                        created_roots[doctype].append(record.name)
                except Exception as exc:
                    failures.append({{"doctype": doctype, "record_index": index + 1,
                                     "error": str(exc)}})
                finally:
                    persist_manifest()
        manifest["status"] = "failed" if failures else "completed"
        manifest["completed_at"] = __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).isoformat()
        persist_manifest()
        dependency_records = [
            {{"doctype": record.doctype, "name": record.name, "created": record.created,
              "submitted": record.submitted}}
            for record in executor.records
        ]
        coverage_report.discovered_doctypes.update(requested)
        coverage_report.discovered_doctypes.update(record.doctype for record in executor.records)
        for record in executor.records:
            coverage_report.mark_created(record.doctype)
            coverage_values.setdefault(record.doctype, {{}}).update(record.values)
        for doctype, values in coverage_values.items():
            coverage_report.add_doctype(provider.get_doctype(doctype), values)
        coverage_report.errors.extend(
            failure["doctype"] + ": " + failure["error"] for failure in failures
        )
        output = {{
            "mode": "seed",
            "site": frappe.local.site,
            "database": frappe.conf.db_name,
            "requested": requested,
            "created_root_counts": {{name: len(names) for name, names in created_roots.items()}},
            "created_root_names": created_roots,
            "dependency_and_document_records": dependency_records,
            "failures": failures,
            "coverage": coverage_report.as_dict(),
            "run_id": run_id,
            "manifest_path": manifest_path,
        }}
        print(json.dumps(output, default=str, indent=2))

        # Print a concise, human-readable summary after the detailed JSON report.
        print("\\nTarget site: " + str(frappe.local.site))
        print("Target database: " + str(frappe.conf.db_name))
        print("DemoStackKit run ID: " + run_id)
        print("Cleanup manifest: " + manifest_path)
        print("Customer/document verification: " + str({{
            doctype: {{
                name: bool(frappe.db.exists(doctype, name))
                for name in names
            }}
            for doctype, names in created_roots.items()
        }}))
        print("\\n" + "=" * 68)
        print("GENERATED DOCUMENTS SUMMARY")
        print("=" * 68)
        print(f'{{"DocType":<32}} {{"Requested":>9}} {{"Created":>9}} {{"Failed":>8}}')
        print("-" * 68)
        for doctype, requested_count in requested.items():
            created_count = len(created_roots.get(doctype, []))
            failed_count = sum(1 for item in failures if item["doctype"] == doctype)
            print(f'{{doctype:<32}} {{requested_count:>9}} {{created_count:>9}} {{failed_count:>8}}')
        total_requested = sum(requested.values())
        total_created = sum(len(names) for names in created_roots.values())
        print("-" * 68)
        print(f'{{"ROOT TOTAL":<32}} {{total_requested:>9}} {{total_created:>9}} {{len(failures):>8}}')

        root_record_names = {{
            name for names in created_roots.values() for name in names
        }}
        dependency_records = [
            record for record in executor.records
            if record.name not in root_record_names
        ]
        dependency_created = sum(1 for record in dependency_records if record.created)
        dependency_reused = sum(1 for record in dependency_records if not record.created)
        submitted_count = sum(1 for record in executor.records if record.submitted)
        print(f"Dependencies: {{len(dependency_records)}} processed "
              f"({{dependency_created}} created, {{dependency_reused}} reused)")
        print(f"Documents submitted: {{submitted_count}}")
        coverage_data = coverage_report.as_dict()
        print(
            "Field coverage: "
            + str(coverage_data["covered_fields"])
            + "/"
            + str(coverage_data["total_fields"])
            + " ("
            + str(coverage_data["coverage_percent"])
            + "%); missing required: "
            + str(len(coverage_data["missing_required"]))
        )
        print(f"Overall result: {{'FAILED' if failures else 'SUCCESS'}}")
        print("=" * 68)

        if failures:
            raise SystemExit(1)
finally:
    frappe.destroy()
"""


if __name__ == "__main__":
    seed_dynamic()
