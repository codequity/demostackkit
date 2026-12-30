"""Static inspection and diagnostics for installed Frappe DocTypes.

This analyzer never creates documents. It reports metadata relationships and
likely generation blockers so a caller can decide which strategy is required.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from demostackkit.seeder.dynamic.classifier import DocTypeCategory, DocTypeClassifier
from demostackkit.seeder.dynamic.dependency import Dependency, DependencyResolver
from demostackkit.seeder.dynamic.metadata import DocTypeInfo, MetadataProvider


@dataclass(frozen=True)
class FieldDiagnostic:
    fieldname: str
    fieldtype: str
    required: bool
    conditional: bool
    target: str = ""
    status: str = "ok"
    message: str = ""
    label: str = ""
    options: str = ""
    default: Any = None
    read_only: bool = False
    hidden: bool = False
    depends_on: str = ""
    mandatory_depends_on: str = ""
    link_filters: str = ""
    length: int | None = None
    precision: int | None = None
    set_only_once: bool = False
    ignore_user_permissions: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "fieldname": self.fieldname,
            "fieldtype": self.fieldtype,
            "required": self.required,
            "conditional": self.conditional,
            "target": self.target,
            "status": self.status,
            "message": self.message,
            "label": self.label,
            "options": self.options,
            "default": self.default,
            "read_only": self.read_only,
            "hidden": self.hidden,
            "depends_on": self.depends_on,
            "mandatory_depends_on": self.mandatory_depends_on,
            "link_filters": self.link_filters,
            "length": self.length,
            "precision": self.precision,
            "set_only_once": self.set_only_once,
            "ignore_user_permissions": self.ignore_user_permissions,
        }


@dataclass(frozen=True)
class DocTypeInspection:
    metadata: DocTypeInfo
    category: DocTypeCategory
    fields: tuple[FieldDiagnostic, ...]
    dependencies: tuple[Dependency, ...]
    reverse_associations: tuple[Dependency, ...]
    doctype_warnings: tuple[str, ...] = ()

    @property
    def warnings(self) -> tuple[FieldDiagnostic, ...]:
        return tuple(field for field in self.fields if field.status != "ok")

    def as_dict(self) -> dict[str, Any]:
        info = self.metadata
        return {
            "doctype": info.name,
            "module": info.module,
            "app": info.app,
            "category": self.category.value,
            "custom": info.custom,
            "istable": info.istable,
            "issingle": info.issingle,
            "is_submittable": info.is_submittable,
            "is_tree": info.is_tree,
            "is_virtual": info.is_virtual,
            "autoname": info.autoname,
            "fields": [field.as_dict() for field in self.fields],
            "dependencies": [dependency_as_dict(edge) for edge in self.dependencies],
            "reverse_associations": [
                dependency_as_dict(edge) for edge in self.reverse_associations
            ],
            "doctype_warnings": list(self.doctype_warnings),
            "warning_count": len(self.warnings) + len(self.doctype_warnings),
        }


def dependency_as_dict(edge: Dependency) -> dict[str, Any]:
    return {
        "source": edge.source,
        "target": edge.target,
        "fieldname": edge.fieldname,
        "kind": edge.kind,
        "required": edge.required,
        "child": edge.child,
        "conditional": edge.conditional,
        "association": edge.association,
    }


class DocTypeAnalyzer:
    """Inspect metadata without mutating the connected Frappe site."""

    def __init__(
        self,
        provider: MetadataProvider,
        classifier: DocTypeClassifier | None = None,
    ) -> None:
        self.provider = provider
        self.classifier = classifier or DocTypeClassifier()
        self.dependencies = DependencyResolver(provider)

    def inspect(self, doctype: str, *, include_reverse: bool = True) -> DocTypeInspection:
        info = self.provider.get_doctype(doctype)
        known = set(self.provider.list_doctypes())
        diagnostics: list[FieldDiagnostic] = []
        for field in info.fields:
            target = ""
            status, message = "ok", ""
            conditional = bool(field.depends_on or field.mandatory_depends_on)
            if field.fieldtype == "Link":
                target = field.options
                if not target:
                    status, message = "invalid", "Link field has no target DocType"
                elif target not in known:
                    status, message = (
                        "missing_target",
                        f"Target DocType {target!r} is not installed",
                    )
                else:
                    target_info = self.provider.get_doctype(target)
                    if target_info.istable or target_info.issingle or target_info.is_virtual:
                        status, message = (
                            "non_standalone_target",
                            (f"Link target {target!r} is a child, single, or virtual DocType"),
                        )
            elif field.fieldtype == "Dynamic Link":
                target = field.options
                controller = next(
                    (candidate for candidate in info.fields if candidate.fieldname == target),
                    None,
                )
                if not target or controller is None:
                    status, message = (
                        "invalid_controller",
                        ("Dynamic Link controller field is missing"),
                    )
                elif controller.fieldtype not in {"Link", "Select"}:
                    status, message = (
                        "invalid_controller",
                        (f"Dynamic Link controller {target!r} must be Link or Select"),
                    )
            elif field.fieldtype in {"Table", "Table MultiSelect"}:
                target = field.options
                if not target or target not in known:
                    status, message = (
                        "missing_child",
                        (f"Child DocType {target!r} is not installed"),
                    )
                elif not self.provider.get_doctype(target).istable:
                    status, message = (
                        "not_child",
                        (f"Table target {target!r} is not marked as a child DocType"),
                    )
            elif field.fieldtype == "Select" and not field.options.strip():
                if field.required:
                    status, message = (
                        "required_select_without_options",
                        ("Required Select field has no configured options"),
                    )
            diagnostics.append(
                FieldDiagnostic(
                    field.fieldname,
                    field.fieldtype,
                    field.required,
                    conditional,
                    target,
                    status,
                    message,
                    field.label,
                    field.options,
                    field.default,
                    field.read_only,
                    field.hidden,
                    field.depends_on,
                    field.mandatory_depends_on,
                    field.link_filters,
                    field.length,
                    field.precision,
                    field.set_only_once,
                    field.ignore_user_permissions,
                )
            )
        direct = tuple(self.dependencies.direct(doctype))
        reverse = (
            tuple(self.dependencies.reverse_dynamic_link_parents(doctype))
            if include_reverse
            else ()
        )
        doctype_warnings = ()
        if info.is_submittable and info.module in {
            "Accounts",
            "Assets",
            "Buying",
            "Manufacturing",
            "Selling",
            "Stock",
            "Subcontracting",
        }:
            doctype_warnings = (
                "Submittable ERPNext transactions require a module-specific strategy "
                "for coherent business data; generic field generation is not sufficient.",
            )
        return DocTypeInspection(
            info,
            self.classifier.classify(info),
            tuple(diagnostics),
            direct,
            reverse,
            doctype_warnings,
        )

    def inspect_all(self, *, app: str | None = None) -> tuple[DocTypeInspection, ...]:
        results = []
        for name in self.provider.list_doctypes():
            inspection = self.inspect(name, include_reverse=False)
            if app and inspection.metadata.app.casefold() != app.casefold():
                continue
            results.append(inspection)
        return tuple(results)
