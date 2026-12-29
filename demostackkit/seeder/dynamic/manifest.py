"""Persistent, run-scoped manifest helpers for DemoStackKit generated documents."""

from __future__ import annotations  # noqa: I001

from datetime import datetime, timezone
from typing import Any


MANIFEST_VERSION = 1


def new_manifest(site: str, database: str, run_id: str) -> dict[str, Any]:
    """Create a versioned manifest; it contains only records created by this run."""
    return {
        "manifest_version": MANIFEST_VERSION,
        "run_id": run_id,
        "site": site,
        "database": database,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "running",
        "records": [],
        "cleanup": {"deleted": [], "failed": []},
    }


def record_created(manifest: dict[str, Any], record: Any) -> None:
    """Add a successfully inserted document once; reused documents are never owned."""
    if not record.created or not record.name:
        return
    identity = (record.doctype, record.name)
    if any((item["doctype"], item["name"]) == identity for item in manifest["records"]):
        return
    manifest["records"].append(
        {
            "doctype": record.doctype,
            "name": record.name,
            "created_by_demostackkit": True,
            "submitted": bool(record.submitted),
            "status": "created",
        }
    )


def validate_manifest(payload: Any, *, site: str) -> dict[str, Any]:
    """Reject malformed, foreign-site, or unsupported manifests before cleanup."""
    if not isinstance(payload, dict) or payload.get("manifest_version") != MANIFEST_VERSION:
        raise ValueError("Unsupported or malformed DemoStackKit run manifest")
    if payload.get("site") != site:
        raise ValueError(
            f"Manifest belongs to site {payload.get('site')!r}, not requested site {site!r}"
        )
    records = payload.get("records")
    if not isinstance(records, list):
        raise ValueError("Manifest records must be a list")
    for record in records:
        if (
            not isinstance(record, dict)
            or not record.get("created_by_demostackkit")
            or not isinstance(record.get("doctype"), str)
            or not isinstance(record.get("name"), str)
        ):
            raise ValueError("Manifest contains an invalid or unowned record")
    return payload


def cleanup_candidates(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    """Return still-owned records in reverse creation order (parents before dependencies)."""
    return [
        record
        for record in reversed(manifest["records"])
        if record.get("status") in {"created", "cleanup_failed"}
        and record.get("created_by_demostackkit") is True
    ]
