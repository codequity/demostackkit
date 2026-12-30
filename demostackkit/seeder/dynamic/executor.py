"""Frappe document creation with reusable links, dynamic links and child rows.

The engine is adapter-driven: unit tests use an in-memory gateway, while
production uses FrappeDocumentGateway inside a connected Frappe process.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import Any, Protocol

from demostackkit.seeder.dynamic.conditions import evaluate_frappe_condition
from demostackkit.seeder.dynamic.field_generator import FieldGeneratorRegistry, GenerationContext
from demostackkit.seeder.dynamic.metadata import DocTypeInfo, FieldInfo, MetadataProvider
from demostackkit.seeder.dynamic.strategies import StrategyRegistry


class DocumentGateway(Protocol):
    def exists(self, doctype: str, filters: dict[str, Any]) -> str | None: ...
    def create(self, doctype: str, values: dict[str, Any]) -> Any: ...
    def save(self, document: Any) -> Any: ...
    def submit(self, document: Any) -> Any: ...
    def get_values(
        self, doctype: str, fieldname: str, filters: dict[str, Any] | None = None
    ) -> list[Any]: ...


class FrappeDocumentGateway:
    """Thin adapter over Frappe APIs; instantiate only after frappe.connect()."""

    def __init__(self, frappe_module: Any):
        self.frappe = frappe_module

    def exists(self, doctype: str, filters: dict[str, Any]) -> str | None:
        return self.frappe.db.exists(doctype, filters)

    def create(self, doctype: str, values: dict[str, Any]) -> Any:
        return self.frappe.get_doc({"doctype": doctype, **values})

    def save(self, document: Any) -> Any:
        document.insert(ignore_permissions=True)
        # This executor runs in a standalone bench Python process, not a
        # Frappe request. There is no request lifecycle to commit successful
        # inserts before frappe.destroy() closes the connection.
        self.frappe.db.commit()
        return document

    def submit(self, document: Any) -> Any:
        if getattr(document, "docstatus", 0) == 0:
            document.submit()
            self.frappe.db.commit()
        return document

    def get_values(
        self, doctype: str, fieldname: str, filters: dict[str, Any] | None = None
    ) -> list[Any]:
        return self.frappe.get_all(doctype, filters=filters or {}, pluck=fieldname)


@dataclass
class ExecutionPolicy:
    """Controls idempotency and lifecycle without bypassing controller validation."""

    submit: bool = True
    reuse_existing: bool = True
    max_child_rows: int = 3
    max_depth: int = 12
    existing_filters: dict[str, dict[str, Any]] = field(default_factory=dict)
    require_strategy_for_erpnext_transactions: bool = True
    submit_doctypes: set[str] = field(default_factory=set)


@dataclass
class ExecutionRecord:
    doctype: str
    name: str
    created: bool
    submitted: bool = False
    values: dict[str, Any] = field(default_factory=dict)


class DynamicDocumentExecutor:
    """Build documents recursively while respecting Frappe's document lifecycle."""

    def __init__(
        self,
        provider: MetadataProvider,
        gateway: DocumentGateway,
        generators: FieldGeneratorRegistry | None = None,
        *,
        policy: ExecutionPolicy | None = None,
        strategies: dict[str, Callable[[dict[str, Any], GenerationContext], dict[str, Any]]]
        | StrategyRegistry
        | None = None,
        progress_callback: Callable[[ExecutionRecord], None] | None = None,
    ):
        self.provider = provider
        self.gateway = gateway
        self.generators = generators or FieldGeneratorRegistry()
        self.policy = policy or ExecutionPolicy()
        self.strategies = strategies or {}
        self.progress_callback = progress_callback
        self._records: list[ExecutionRecord] = []
        self._resolving: set[str] = set()

    def create(
        self, doctype: str, context: GenerationContext, overrides: dict[str, Any] | None = None
    ) -> ExecutionRecord:
        return self._create(doctype, context, overrides or {}, depth=0)

    def _create(
        self, doctype: str, context: GenerationContext, overrides: dict[str, Any], depth: int
    ) -> ExecutionRecord:
        if depth > self.policy.max_depth:
            raise RuntimeError(f"Maximum document dependency depth exceeded at {doctype}")
        meta = self.provider.get_doctype(doctype)
        if meta.istable or meta.issingle or meta.is_virtual:
            raise ValueError(f"{doctype} cannot be inserted as a standalone document")
        if (
            self.policy.require_strategy_for_erpnext_transactions
            and meta.is_submittable
            and meta.module
            in {
                "Accounts",
                "Assets",
                "Buying",
                "Manufacturing",
                "Selling",
                "Stock",
                "Subcontracting",
            }
            and not self._has_strategy(meta)
        ):
            raise ValueError(
                f"{doctype} is a submittable ERPNext transaction and requires a "
                "module-specific DocTypeStrategy"
            )
        # Each document gets an isolated value scope. Without this, values from
        # the previous generated record can satisfy a later Dynamic Link field.
        local_context = replace(
            context,
            values=dict(context.values),
            explicit_values=dict(overrides),
        )
        values = self._build_values(meta, local_context, overrides, depth)
        filters = self.policy.existing_filters.get(doctype, {})
        if self.policy.reuse_existing and filters:
            existing = self.gateway.exists(doctype, filters)
            if existing:
                record = ExecutionRecord(doctype, str(existing), False, False, values)
                self._records.append(record)
                self._remember_reference(context, doctype, record.name)
                if self.progress_callback:
                    self.progress_callback(record)
                return record
        document = self.gateway.create(doctype, values)
        saved = self.gateway.save(document)
        # Register the inserted draft immediately. If submission subsequently
        # fails, the run manifest can still clean up this partially completed
        # document rather than orphaning it outside the manifest.
        record = ExecutionRecord(doctype, str(getattr(saved, "name", "")), True, False, values)
        self._records.append(record)
        self._remember_reference(context, doctype, record.name)
        should_submit = self.policy.submit or doctype in self.policy.submit_doctypes
        if should_submit and meta.is_submittable:
            saved = self.gateway.submit(saved)
            record.submitted = True
        if self.progress_callback:
            self.progress_callback(record)
        return record

    @staticmethod
    def _remember_reference(context: GenerationContext, doctype: str, name: str) -> None:
        """Cache persisted document names for later Link and Dynamic Link resolution."""
        if name:
            names = context.reference_cache.setdefault(doctype, [])
            if name not in names:
                names.append(name)

    def _build_values(
        self, meta: DocTypeInfo, context: GenerationContext, overrides: dict[str, Any], depth: int
    ) -> dict[str, Any]:
        values: dict[str, Any] = {}
        # Seed controllers from overrides before walking fields so Dynamic Link
        # resolution is independent of field order in the DocType definition.
        context.values.update(overrides)
        for info in meta.fields:
            if info.fieldname in overrides:
                if info.fieldtype in {"Table", "Table MultiSelect"} and isinstance(
                    overrides[info.fieldname], list
                ):
                    values[info.fieldname] = self._child_rows(
                        info, context, depth + 1, seed_rows=overrides[info.fieldname]
                    )
                else:
                    values[info.fieldname] = overrides[info.fieldname]
                context.values[info.fieldname] = values[info.fieldname]
                continue
            if (
                info.hidden
                or info.read_only
                or info.fieldtype
                in {"Section Break", "Column Break", "Tab Break", "HTML", "Button", "Image"}
            ):
                continue
            if info.fieldtype in {"Table", "Table MultiSelect"}:
                # Optional child tables often represent conditional business
                # structures (party accounts, bank mappings, credit limits).
                # Random partial rows can violate controller invariants even
                # when every individual field looks valid. Generate rows only
                # for statically required tables; strategies/overrides can
                # explicitly populate optional tables when appropriate.
                values[info.fieldname] = (
                    self._child_rows(info, context, depth + 1) if info.required else []
                )
            elif info.fieldtype == "Dynamic Link":
                values[info.fieldname] = self._dynamic_link(meta, info, values, context, depth + 1)
            elif info.fieldtype == "Link":
                values[info.fieldname] = self._link(info, context, depth + 1)
            else:
                result = self.generators.generate(info, context)
                if result.supported:
                    values[info.fieldname] = result.value
                    context.values[info.fieldname] = result.value
                elif info.required:
                    raise ValueError(
                        f"Required field {meta.name}.{info.fieldname}: {result.reason}"
                    )
            if info.fieldname in values:
                context.values[info.fieldname] = values[info.fieldname]
        # Prompt-named DocTypes (for example Operation) need an explicit
        # document name even though "name" is not a DocField in metadata.
        if "name" in overrides:
            values["name"] = overrides["name"]
        if isinstance(self.strategies, StrategyRegistry):
            values = self.strategies.generate(meta.name, meta, values, context)
        else:
            strategy = self.strategies.get(meta.name)
            if strategy:
                values.update(strategy(values, context))
        for field_info in meta.fields:
            if not field_info.mandatory_depends_on:
                continue
            condition_met = evaluate_frappe_condition(
                field_info.mandatory_depends_on, values
            )
            value = values.get(field_info.fieldname)
            if condition_met and (value is None or value == "" or value == []):
                raise ValueError(
                    f"Conditionally required field {meta.name}.{field_info.fieldname} "
                    f"is missing because {field_info.mandatory_depends_on!r} is true"
                )
        return values

    def _has_strategy(self, metadata: DocTypeInfo) -> bool:
        if isinstance(self.strategies, StrategyRegistry):
            return self.strategies.resolve(metadata.name, metadata) is not None
        return metadata.name in self.strategies

    def _link(self, info: FieldInfo, context: GenerationContext, depth: int) -> Any:
        # Respect an explicit DocField default before attempting resolution.
        if info.default not in (None, ""):
            self._remember_reference(context, info.options, str(info.default))
            return info.default
        if context.link_resolver:
            resolved = context.link_resolver(info.options, info)
            if resolved:
                self._remember_reference(context, info.options, str(resolved))
                return resolved
            # A resolver is an explicit policy: do not silently fall back to an
            # arbitrary record when it cannot supply a compatible value.
            if not info.required:
                return None
        # Optional Link fields are frequently semantically constrained (for
        # example, a bank account must be a non-group Account of type Bank).
        # Choosing the first row from a Link target table is unsafe. Leave these
        # fields empty unless a resolver explicitly supplies a compatible value.
        if not info.required:
            return None
        filters, filters_supported = self._static_link_filters(info)
        candidates = (
            self.gateway.get_values(info.options, "name", filters) if filters_supported else []
        )
        if info.options == "DocType":
            # The DocType table also contains child tables, Singles and virtual
            # DocTypes. Frappe validators reject those in places that require a
            # standalone document type (for example accounting dimensions).
            candidates = [name for name in candidates if self._is_standalone_doctype(str(name))]
        if candidates:
            cached_names = context.reference_cache.get(info.options, [])
            for cached_name in reversed(cached_names):
                if cached_name in candidates:
                    return cached_name
            selected = str(candidates[0])
            self._remember_reference(context, info.options, selected)
            return selected
        key = f"{info.options}:{info.fieldname}"
        if key in self._resolving:
            raise ValueError(f"Unresolvable cyclic required Link: {info.options}.{info.fieldname}")
        self._resolving.add(key)
        try:
            target = self.provider.get_doctype(info.options)
            if target.istable or target.issingle or target.is_virtual:
                raise ValueError(f"Cannot auto-create linked DocType {info.options}")
            record = self._create(info.options, context, {}, depth)
            return record.name
        finally:
            self._resolving.remove(key)

    @staticmethod
    def _static_link_filters(info: FieldInfo) -> tuple[dict[str, Any], bool]:
        """Translate only safe, static Frappe link_filters into server filters.

        Client-side expressions (for example doc.company) are deliberately not
        evaluated. In that case a domain strategy must provide a compatible
        value; selecting an arbitrary row is unsafe.
        """
        if not info.link_filters:
            return {}, True
        try:
            conditions = json.loads(info.link_filters)
        except (TypeError, ValueError):
            return {}, False
        if not isinstance(conditions, list) or not conditions:
            return {}, False
        filters: dict[str, Any] = {}
        for condition in conditions:
            if (
                not isinstance(condition, list)
                or len(condition) != 4
                or condition[0] != info.options
                or condition[2] != "="
                or not isinstance(condition[1], str)
                or not condition[1]
            ):
                return {}, False
            value = condition[3]
            if isinstance(value, str) and ("doc." in value or value.startswith("eval:")):
                return {}, False
            filters[condition[1]] = value
        return filters, True

    def _is_standalone_doctype(self, name: str) -> bool:
        try:
            target = self.provider.get_doctype(name)
        except (KeyError, LookupError):
            return False
        return not (target.istable or target.issingle or target.is_virtual)

    def _dynamic_link(
        self,
        meta: DocTypeInfo,
        info: FieldInfo,
        values: dict[str, Any],
        context: GenerationContext,
        depth: int,
    ) -> Any:
        controller = values.get(info.options) or context.values.get(info.options)
        if not controller:
            if info.required:
                raise ValueError(
                    f"Dynamic Link {meta.name}.{info.fieldname} needs controller {info.options}"
                )
            return None
        if str(controller) not in set(self.provider.list_doctypes()):
            if info.required:
                raise ValueError(
                    f"Dynamic Link {meta.name}.{info.fieldname} targets unknown "
                    f"DocType {controller!r}"
                )
            return None
        cached_names = context.reference_cache.get(str(controller), [])
        if cached_names:
            # Spread repeated Dynamic Links across available references.
            index = max(0, context.record_index) % len(cached_names)
            return cached_names[index]
        target = self.gateway.get_values(str(controller), "name")
        if target:
            selected = str(target[0])
            self._remember_reference(context, str(controller), selected)
            return selected
        if info.required:
            raise ValueError(
                f"Dynamic Link {meta.name}.{info.fieldname} has no record in {controller}"
            )
        return None

    def _child_rows(
        self,
        info: FieldInfo,
        context: GenerationContext,
        depth: int,
        seed_rows: list[dict[str, Any]] | None = None,
    ) -> list[dict[str, Any]]:
        if depth > self.policy.max_depth:
            raise RuntimeError(f"Maximum child-table depth exceeded at {info.options}")
        child_meta = self.provider.get_doctype(info.options)
        if not child_meta.istable:
            raise ValueError(
                f"{info.options} referenced by {info.fieldname} is not a child DocType"
            )
        rows: list[dict[str, Any]] = []
        row_seeds = (
            seed_rows if seed_rows is not None else [{} for _ in range(self.policy.max_child_rows)]
        )
        for seed_row in row_seeds:
            row: dict[str, Any] = dict(seed_row)
            row_supported = True
            for child_field in child_meta.fields:
                if child_field.fieldname in row:
                    continue
                if (
                    child_field.hidden
                    or child_field.read_only
                    or child_field.fieldtype
                    in {"Section Break", "Column Break", "Tab Break", "HTML", "Button", "Image"}
                ):
                    continue
                if child_field.fieldtype in {"Table", "Table MultiSelect"}:
                    row[child_field.fieldname] = (
                        self._child_rows(child_field, context, depth + 1)
                        if child_field.required
                        else []
                    )
                elif child_field.fieldtype == "Link":
                    row[child_field.fieldname] = self._link(child_field, context, depth + 1)
                elif child_field.fieldtype == "Dynamic Link":
                    row[child_field.fieldname] = self._dynamic_link(
                        child_meta, child_field, row, context, depth + 1
                    )
                else:
                    result = self.generators.generate(child_field, context)
                    if result.supported:
                        row[child_field.fieldname] = result.value
                    elif child_field.required:
                        # An unusable optional child row must not block its parent.
                        # This occurs for child DocTypes whose required Select fields
                        # have no configured options.
                        row_supported = False
                        break
            if row and row_supported:
                rows.append(row)
        if info.required and not rows:
            raise ValueError(
                f"Required child table {info.fieldname} ({info.options}) has no generatable rows"
            )
        return rows

    @property
    def records(self) -> tuple[ExecutionRecord, ...]:
        return tuple(self._records)
