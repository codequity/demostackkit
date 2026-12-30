"""Execute metadata-driven document generation against a Frappe site."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Protocol

from demostackkit.seeder.manifest import SeedManifest
from demostackkit.seeder.schema import DocTypeSchema
from demostackkit.seeder.strategies import (
    GenerationContext,
    MasterDataStrategy,
    TransactionDataStrategy,
)


class DocumentClient(Protocol):
    def execute(self, python_expr: str) -> Any: ...


@dataclass
class GenerationResult:
    doctype: str
    requested: int
    created: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def succeeded(self) -> int:
        return len(self.created)


class DynamicSeedEngine:
    """Generate, insert and record documents using inspected DocType schemas.

    The engine never guesses required Link values. It inserts each candidate
    through Frappe's normal document API, so controller validations remain the
    final authority. Failed rows are reported and are not added to the manifest.
    """

    def __init__(
        self,
        client: DocumentClient,
        master_strategy: MasterDataStrategy,
        transaction_strategy: TransactionDataStrategy,
        manifest: SeedManifest,
    ) -> None:
        self.client = client
        self.master_strategy = master_strategy
        self.transaction_strategy = transaction_strategy
        self.manifest = manifest

    def generate(
        self,
        schema: DocTypeSchema,
        count: int,
        *,
        phase: str,
        context: GenerationContext | None = None,
        child_rows: dict[str, list[dict[str, Any]]] | None = None,
        seed_key_prefix: str | None = None,
    ) -> GenerationResult:
        if count < 0:
            raise ValueError("count must be >= 0")
        if phase not in {"master", "transactions"}:
            raise ValueError("phase must be 'master' or 'transactions'")
        if phase == "transactions" and schema.istable:
            raise ValueError(f"Cannot generate child DocType {schema.name} as a transaction parent")
        result = GenerationResult(schema.name, count)
        prefix = seed_key_prefix or schema.name.lower().replace(" ", "-")

        for index in range(1, count + 1):
            if phase == "master":
                payload = self.master_strategy.generate(schema, index, context)
            else:
                payload = self.transaction_strategy.generate_transaction(
                    schema, index, context, child_rows
                )

            unresolved = payload.pop("_unresolved_required_links", [])
            if unresolved:
                result.skipped.append(
                    f"{index}: unresolved required Link fields: {', '.join(unresolved)}"
                )
                continue

            payload["doctype"] = schema.name
            try:
                expression = (
                    "frappe.get_doc(" + json.dumps(payload, default=str) +
                    ").insert(ignore_permissions=True).name"
                )
                name = self.client.execute(expression)
                if not isinstance(name, str) or not name:
                    raise RuntimeError(f"Frappe returned no document name: {name!r}")
                result.created.append(name)
                self.manifest.add(
                    schema.name, name, phase, seed_key=f"{prefix}:{index}"
                )
            except Exception as exc:
                result.errors.append(f"{index}: {type(exc).__name__}: {exc}")
        return result
