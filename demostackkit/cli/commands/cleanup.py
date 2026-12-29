"""Safely remove only documents owned by a DemoStackKit generation run."""

from __future__ import annotations

import json
import subprocess
from typing import Annotated, Any

import typer

from demostackkit.cli.console import console


def cleanup(
    site: Annotated[str, typer.Option("--site", help="Frappe site name")],
    run_id: Annotated[
        str | None, typer.Option("--run-id", help="Specific DemoStackKit generation run")
    ] = None,
    dry_run: Annotated[
        bool,
        typer.Option(
            "--dry-run/--execute",
            help="Preview cleanup (default) or execute deletions",
        ),
    ] = True,
    yes: Annotated[
        bool, typer.Option("--yes", "-y", help="Skip confirmation when using --execute")
    ] = False,
    container: Annotated[
        str, typer.Option("--container", help="Backend Docker container")
    ] = "demostackkit-backend-1",
    bench_path: Annotated[
        str, typer.Option("--bench-path", help="Bench path inside container")
    ] = "/home/frappe/frappe-bench",
) -> None:
    """Clean DemoStackKit-created documents without deleting existing site data."""
    if not site.strip():
        raise typer.BadParameter("--site must be non-empty")
    if not dry_run and not yes:
        if not typer.confirm(
            f"Delete only documents recorded as created by DemoStackKit on {site!r}?",
            default=False,
        ):
            raise typer.Abort()

    package_dir = __import__("pathlib").Path(__file__).resolve().parents[2]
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
            _build_script(
                {"site": site, "run_id": run_id, "dry_run": dry_run, "bench_path": bench_path}
            ),
        ]
        result = subprocess.run(command, capture_output=True, text=True, check=False, timeout=1800)
    except (OSError, subprocess.TimeoutExpired, RuntimeError) as exc:
        console.print(f"[red]Cleanup could not run: {exc}[/red]")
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
    if result.stdout:
        console.print(result.stdout.rstrip())
    if result.returncode:
        if result.stderr:
            console.print(f"[red]{result.stderr.rstrip()}[/red]")
        raise typer.Exit(result.returncode)


def _build_script(options: dict[str, Any]) -> str:
    """Build an isolated backend cleanup script; never uses force deletion."""
    encoded = json.dumps(options)
    return f"""
import json, os, tempfile, frappe
opts = json.loads({encoded!r})
frappe.init(site=opts["site"], sites_path=opts["bench_path"] + "/sites")
frappe.connect()
try:
    from demostackkit.seeder.dynamic.manifest import validate_manifest, cleanup_candidates

    manifest_dir = os.path.join(
        opts["bench_path"], "sites", opts["site"], "private", "files",
        "demostackkit", "manifests"
    )
    if not os.path.isdir(manifest_dir):
        raise FileNotFoundError(
            "No DemoStackKit manifests found for site " + opts["site"]
        )
    requested_run = opts.get("run_id")
    if requested_run:
        if (
            not requested_run.startswith("demo-")
            or "/" in requested_run
            or "\\\\" in requested_run
        ):
            raise ValueError("Invalid DemoStackKit run ID")
        requested_path = os.path.join(manifest_dir, requested_run + ".json")
        if not os.path.isfile(requested_path):
            raise FileNotFoundError("Run manifest not found: " + requested_run)
        manifest_paths = [requested_path]
    else:
        # Default cleanup covers every generation run, newest first. This makes
        # one command clean all DemoStackKit-owned data on the site.
        manifest_paths = sorted(
            [
                os.path.join(manifest_dir, filename)
                for filename in os.listdir(manifest_dir)
                if filename.endswith(".json")
            ],
            key=os.path.getmtime,
            reverse=True,
        )

    runs = []
    for manifest_path in manifest_paths:
        with open(manifest_path, encoding="utf-8") as manifest_file:
            manifest = validate_manifest(json.load(manifest_file), site=frappe.local.site)
        candidates = cleanup_candidates(manifest)
        if candidates:
            runs.append({{
                "path": manifest_path,
                "manifest": manifest,
                "candidates": candidates,
            }})

    candidate_total = sum(len(run["candidates"]) for run in runs)
    preview = [
        {{
            "run_id": run["manifest"]["run_id"],
            "manifest_path": run["path"],
            "doctype": item["doctype"],
            "name": item["name"],
            "submitted": item.get("submitted", False),
            "exists": bool(frappe.db.exists(item["doctype"], item["name"])),
        }}
        for run in runs
        for item in run["candidates"]
    ]
    print(json.dumps({{
        "mode": "cleanup-dry-run" if opts["dry_run"] else "cleanup",
        "site": frappe.local.site,
        "run_count": len(runs),
        "candidate_count": candidate_total,
        "candidates": preview,
        "preserves_existing_records": True,
        "preserves_site_and_volumes": True,
    }}, indent=2))

    if opts["dry_run"]:
        print("Dry run only. Re-run with --execute to delete these owned records.")
    else:
        deleted = []
        failed = []
        for run in runs:
            manifest = run["manifest"]
            manifest_path = run["path"]
            run_deleted = []
            run_failed = []
            for item in run["candidates"]:
                doctype, name = item["doctype"], item["name"]
                try:
                    if not frappe.db.exists(doctype, name):
                        item["status"] = "missing"
                        deleted_item = {{
                            "run_id": manifest["run_id"],
                            "doctype": doctype,
                            "name": name,
                            "status": "already_missing",
                        }}
                        deleted.append(deleted_item)
                        run_deleted.append(deleted_item)
                    else:
                        doc = frappe.get_doc(doctype, name)
                        if getattr(doc, "docstatus", 0) == 1:
                            doc.cancel()
                            frappe.db.commit()
                        # Frappe protects links from records outside this run.
                        frappe.delete_doc(doctype, name, ignore_permissions=True)
                        frappe.db.commit()
                        item["status"] = "deleted"
                        deleted_item = {{
                            "run_id": manifest["run_id"],
                            "doctype": doctype,
                            "name": name,
                            "status": "deleted",
                        }}
                        deleted.append(deleted_item)
                        run_deleted.append(deleted_item)
                except Exception as exc:
                    frappe.db.rollback()
                    item["status"] = "cleanup_failed"
                    item["cleanup_error"] = str(exc)
                    failed_item = {{
                        "run_id": manifest["run_id"],
                        "doctype": doctype,
                        "name": name,
                        "error": str(exc),
                    }}
                    failed.append(failed_item)
                    run_failed.append(failed_item)

                manifest.setdefault("cleanup", {{}})["deleted"] = run_deleted
                manifest["cleanup"]["failed"] = run_failed
                fd, temporary_path = tempfile.mkstemp(
                    prefix=manifest["run_id"] + ".", suffix=".tmp", dir=manifest_dir
                )
                try:
                    with os.fdopen(fd, "w", encoding="utf-8") as output:
                        json.dump(manifest, output, indent=2, default=str)
                        output.flush()
                        os.fsync(output.fileno())
                    os.replace(temporary_path, manifest_path)
                finally:
                    if os.path.exists(temporary_path):
                        os.unlink(temporary_path)

            manifest["status"] = "cleaned" if not run_failed else "cleanup_partial"
            manifest.setdefault("cleanup", {{}})["deleted"] = run_deleted
            manifest["cleanup"]["failed"] = run_failed
            fd, temporary_path = tempfile.mkstemp(
                prefix=manifest["run_id"] + ".", suffix=".tmp", dir=manifest_dir
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as output:
                    json.dump(manifest, output, indent=2, default=str)
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(temporary_path, manifest_path)
            finally:
                if os.path.exists(temporary_path):
                    os.unlink(temporary_path)

        print(json.dumps({{
            "deleted_count": len(deleted),
            "failed_count": len(failed),
            "deleted": deleted,
            "failed": failed,
        }}, indent=2))
        if failed:
            raise SystemExit(1)
finally:
    frappe.destroy()
"""


if __name__ == "__main__":
    cleanup()
