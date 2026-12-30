"""Persistent manifest for generated demo documents and safe cleanup."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol


@dataclass(frozen=True)
class ManifestRecord:
    doctype: str
    name: str
    phase: str
    created_at: str
    seed_key: str = ""
    submitted: bool = False


@dataclass
class SeedManifest:
    industry: str
    site: str
    version: int = 1
    records: list[ManifestRecord] = field(default_factory=list)

    def add(
        self, doctype: str, name: str, phase: str, seed_key: str = "", submitted: bool = False
    ) -> None:
        if any(item.doctype == doctype and item.name == name for item in self.records):
            return
        self.records.append(
            ManifestRecord(
                doctype=doctype,
                name=name,
                phase=phase,
                created_at=datetime.now(timezone.utc).isoformat(),
                seed_key=seed_key,
                submitted=submitted,
            )
        )

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(json.dumps({
            "industry": self.industry,
            "site": self.site,
            "version": self.version,
            "records": [asdict(item) for item in self.records],
        }, indent=2), encoding="utf-8")
        temporary.replace(path)

    @classmethod
    def load(cls, path: Path) -> "SeedManifest":
        raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        if raw.get("version") != 1:
            raise ValueError(f"Unsupported manifest version: {raw.get('version')}")
        return cls(
            industry=raw["industry"],
            site=raw["site"],
            version=1,
            records=[ManifestRecord(**item) for item in raw.get("records", [])],
        )

    def cleanup_order(self) -> list[ManifestRecord]:
        """Return reverse creation order so dependants are removed first."""
        return list(reversed(self.records))


class DeleteClient(Protocol):
    def execute(self, python_expr: str) -> Any: ...


class ManifestCleaner:
    """Delete only records explicitly tracked by a manifest."""

    def __init__(self, client: DeleteClient) -> None:
        self.client = client

    def cleanup(self, manifest: SeedManifest, *, dry_run: bool = True) -> list[str]:
        deleted: list[str] = []
        for record in manifest.cleanup_order():
            if dry_run:
                deleted.append(f"DRY-RUN {record.doctype}: {record.name}")
                continue
            # Use Frappe's delete_doc so controller hooks and child rows are handled.
            import json

            doctype = json.dumps(record.doctype)
            name = json.dumps(record.name)
            self.client.execute(f"frappe.delete_doc({doctype}, {name}, force=1, ignore_permissions=True)")
            deleted.append(f"DELETED {record.doctype}: {record.name}")
        return deleted
