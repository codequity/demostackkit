"""Recursive dependency discovery from Frappe DocType metadata."""

from __future__ import annotations

from dataclasses import dataclass

from demostackkit.seeder.dynamic.metadata import MetadataProvider


@dataclass(frozen=True)
class Dependency:
    source: str
    target: str
    fieldname: str
    kind: str
    required: bool
    child: bool = False
    conditional: bool = False
    association: bool = False


class DependencyResolver:
    """Resolve Link, Dynamic Link, Table and fetch-from relationships."""

    def __init__(self, provider: MetadataProvider):
        self.provider = provider

    def direct(self, doctype: str) -> list[Dependency]:
        info = self.provider.get_doctype(doctype)
        result: list[Dependency] = []
        for df in info.fields:
            if df.fieldtype == "Link" and df.options:
                result.append(
                    Dependency(
                        doctype,
                        df.options,
                        df.fieldname,
                        "link",
                        df.required,
                        conditional=bool(df.mandatory_depends_on),
                    )
                )
            elif df.fieldtype == "Dynamic Link":
                result.append(
                    Dependency(
                        doctype,
                        df.options,
                        df.fieldname,
                        "dynamic_link",
                        df.required,
                        conditional=bool(df.mandatory_depends_on),
                    )
                )
            elif df.fieldtype in {"Table", "Table MultiSelect"} and df.options:
                result.append(
                    Dependency(
                        doctype,
                        df.options,
                        df.fieldname,
                        df.fieldtype.lower(),
                        df.required,
                        True,
                        bool(df.mandatory_depends_on),
                    )
                )
            elif df.fetch_from:
                source_field = df.fetch_from.split(".", 1)[0]
                source = next((f for f in info.fields if f.fieldname == source_field), None)
                if source and source.fieldtype == "Link" and source.options:
                    result.append(
                        Dependency(
                            doctype,
                            source.options,
                            df.fieldname,
                            "fetch_from",
                            False,
                            conditional=bool(df.mandatory_depends_on),
                        )
                    )
        return result

    def reverse_dynamic_link_parents(self, target_doctype: str) -> list[Dependency]:
        """Find standalone DocTypes that link to *target_doctype* through a Dynamic Link child table.

        Frappe patterns such as Address.links and Contact.links store the
        referenced DocType and document name in a child table. Those links
        cannot be discovered by walking fields on the target DocType, so scan
        installed DocType metadata and inspect each parent table's child schema.
        """
        known = set(self.provider.list_doctypes())
        if target_doctype not in known:
            raise ValueError(f"Unknown DocType: {target_doctype}")
        matches: dict[tuple[str, str, str], Dependency] = {}
        for parent_name in sorted(known):
            parent = self.provider.get_doctype(parent_name)
            if parent.istable or parent.issingle or parent.is_virtual:
                continue
            for parent_field in parent.fields:
                if (
                    parent_field.fieldtype not in {"Table", "Table MultiSelect"}
                    or not parent_field.options
                ):
                    continue
                if parent_field.options not in known:
                    continue
                child = self.provider.get_doctype(parent_field.options)
                if not child.istable:
                    continue
                for dynamic_field in child.fields:
                    if dynamic_field.fieldtype != "Dynamic Link" or not dynamic_field.options:
                        continue
                    controller = next(
                        (
                            field
                            for field in child.fields
                            if field.fieldname == dynamic_field.options
                        ),
                        None,
                    )
                    if controller is None:
                        continue
                    # Reverse document links should be controlled by a Link to
                    # the DocType registry. Other Dynamic Link controllers may
                    # point at arbitrary business fields and are not a generic
                    # parent-to-document association.
                    if controller.fieldtype != "Link" or controller.options != "DocType":
                        continue
                    matches[(parent_name, parent_field.fieldname, child.name)] = Dependency(
                        parent_name,
                        target_doctype,
                        parent_field.fieldname,
                        "reverse_dynamic_link",
                        parent_field.required,
                        True,
                        association=True,
                    )
        return sorted(matches.values(), key=lambda edge: (edge.source, edge.fieldname, edge.target))

    def prerequisites(self, roots: list[str]) -> list[Dependency]:
        """Return only safe, mandatory static Link prerequisites.

        Associations, Dynamic Links, fetch-from fields and embedded child tables
        remain visible through :meth:`recursive`, but never trigger creation.
        """
        result: dict[tuple[str, str, str], Dependency] = {}
        pending = list(dict.fromkeys(roots))
        visited: set[str] = set()
        known = set(self.provider.list_doctypes())
        while pending:
            current = pending.pop()
            if current in visited:
                continue
            visited.add(current)
            for edge in self.direct(current):
                if edge.kind != "link" or not edge.required or edge.target not in known:
                    continue
                target = self.provider.get_doctype(edge.target)
                if target.istable or target.issingle or target.is_virtual:
                    continue
                result[(edge.source, edge.target, edge.fieldname)] = edge
                if edge.target not in visited:
                    pending.append(edge.target)
        return sorted(result.values(), key=lambda edge: (edge.source, edge.target, edge.fieldname))

    def recursive(self, roots: list[str], *, include_child_tables: bool = True) -> list[Dependency]:
        visited: set[str] = set()
        edges: dict[tuple[str, str, str], Dependency] = {}
        pending = list(dict.fromkeys(roots))
        known = set(self.provider.list_doctypes())
        while pending:
            current = pending.pop()
            if current in visited:
                continue
            visited.add(current)
            for edge in self.direct(current):
                if edge.target not in known or (edge.child and not include_child_tables):
                    continue
                edges[(edge.source, edge.target, edge.fieldname)] = edge
                if edge.target not in visited:
                    pending.append(edge.target)
        return sorted(edges.values(), key=lambda e: (e.source, e.target, e.fieldname))
