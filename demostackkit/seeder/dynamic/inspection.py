"""Read-only DocType inspection and dependency diagnostics."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from demostackkit.seeder.dynamic.classifier import DocTypeClassifier
from demostackkit.seeder.dynamic.dependency import DependencyResolver
from demostackkit.seeder.dynamic.metadata import DocTypeInfo, MetadataProvider


@dataclass(frozen=True)
class InspectionResult:
    """Machine-readable metadata and dependency report for one or more DocTypes."""

    doctypes: tuple[dict[str, Any], ...]
    dependencies: tuple[dict[str, Any], ...]
    prerequisite_dependencies: tuple[dict[str, Any], ...]
    warnings: tuple[str, ...]

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


class DocTypeInspector:
    """Inspect installed metadata without creating or mutating ERP documents."""

    def __init__(self, provider: MetadataProvider):
        self.provider = provider
        self.resolver = DependencyResolver(provider)
        self.classifier = DocTypeClassifier()

    def inspect(self, roots: list[str] | None = None) -> InspectionResult:
        installed = set(self.provider.list_doctypes())
        selected = sorted(set(roots or installed))
        missing = sorted(set(selected) - installed)
        if missing:
            raise ValueError(f"Unknown DocType(s): {', '.join(missing)}")

        discovered = self.resolver.recursive(selected)
        prerequisites = self.resolver.prerequisites(selected)
        names = set(selected)
        for edge in discovered:
            names.update((edge.source, edge.target))

        docs: list[dict[str, Any]] = []
        warnings: list[str] = []
        for name in sorted(names):
            info = self.provider.get_doctype(name)
            docs.append(self._doctype_dict(info))
            if info.is_virtual:
                warnings.append(f"{name}: virtual DocType; cannot be inserted directly")
            if info.issingle:
                warnings.append(f"{name}: Single DocType; use its singleton document")
            if not info.fields and not (info.issingle or info.is_virtual):
                warnings.append(f"{name}: no fields exposed by metadata provider")

        return InspectionResult(
            tuple(docs),
            tuple(asdict(edge) for edge in discovered),
            tuple(asdict(edge) for edge in prerequisites),
            tuple(warnings),
        )

    def inspect_one(self, doctype: str) -> InspectionResult:
        return self.inspect([doctype])

    def _doctype_dict(self, info: DocTypeInfo) -> dict[str, Any]:
        return {
            "name": info.name,
            "module": info.module,
            "app": info.app,
            "custom": info.custom,
            "allow_rename": info.allow_rename,
            "track_changes": info.track_changes,
            "category": self.classifier.classify(info).value,
            "is_child_table": info.istable,
            "is_single": info.issingle,
            "is_submittable": info.is_submittable,
            "is_tree": info.is_tree,
            "is_virtual": info.is_virtual,
            "autoname": info.autoname,
            "fields": [
                {
                    "fieldname": field.fieldname,
                    "label": field.label,
                    "fieldtype": field.fieldtype,
                    "options": field.options,
                    "required": field.required,
                    "read_only": field.read_only,
                    "hidden": field.hidden,
                    "default": field.default,
                    "fetch_from": field.fetch_from,
                    "depends_on": field.depends_on,
                    "mandatory_depends_on": field.mandatory_depends_on,
                    "set_only_once": field.set_only_once,
                    "precision": field.precision,
                    "length": field.length,
                    "in_list_view": field.in_list_view,
                    "unique": field.unique,
                }
                for field in info.fields
            ],
        }
