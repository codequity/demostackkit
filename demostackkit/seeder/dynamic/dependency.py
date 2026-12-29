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


class DependencyResolver:
    """Resolve Link, Dynamic Link, Table and fetch-from relationships."""

    def __init__(self, provider: MetadataProvider):
        self.provider = provider

    def direct(self, doctype: str) -> list[Dependency]:
        info = self.provider.get_doctype(doctype)
        result: list[Dependency] = []
        for df in info.fields:
            if df.fieldtype == "Link" and df.options:
                result.append(Dependency(doctype, df.options, df.fieldname, "link", df.required))
            elif df.fieldtype == "Dynamic Link":
                result.append(
                    Dependency(doctype, df.options, df.fieldname, "dynamic_link", df.required)
                )
            elif df.fieldtype in {"Table", "Table MultiSelect"} and df.options:
                result.append(
                    Dependency(
                        doctype, df.options, df.fieldname, df.fieldtype.lower(), df.required, True
                    )
                )
            elif df.fetch_from:
                source_field = df.fetch_from.split(".", 1)[0]
                source = next((f for f in info.fields if f.fieldname == source_field), None)
                if source and source.fieldtype == "Link" and source.options:
                    result.append(
                        Dependency(doctype, source.options, df.fieldname, "fetch_from", False)
                    )
        return result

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
