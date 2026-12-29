"""Runtime Frappe metadata discovery; Frappe is injected for testability."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass(frozen=True)
class FieldInfo:
    fieldname: str
    fieldtype: str
    label: str = ""
    options: str = ""
    required: bool = False
    read_only: bool = False
    hidden: bool = False
    default: Any = None
    fetch_from: str = ""
    depends_on: str = ""
    mandatory_depends_on: str = ""
    set_only_once: bool = False
    precision: int | None = None
    length: int | None = None
    in_list_view: bool = False
    unique: bool = False
    link_filters: str = ""
    ignore_user_permissions: bool = False


@dataclass(frozen=True)
class DocTypeInfo:
    name: str
    module: str = ""
    istable: bool = False
    issingle: bool = False
    is_submittable: bool = False
    is_tree: bool = False
    is_virtual: bool = False
    autoname: str = ""
    fields: tuple[FieldInfo, ...] = field(default_factory=tuple)
    app: str = ""
    custom: bool = False
    allow_rename: bool = False
    track_changes: bool = False


class MetadataProvider(Protocol):
    def list_doctypes(self) -> list[str]: ...
    def get_doctype(self, name: str) -> DocTypeInfo: ...


class FrappeMetadataProvider:
    """Discover installed DocTypes using the connected Frappe site."""

    def __init__(self, frappe_module: Any):
        self.frappe = frappe_module
        self._cache: dict[str, DocTypeInfo] = {}

    def list_doctypes(self) -> list[str]:
        return sorted(set(self.frappe.get_all("DocType", pluck="name")))

    def get_doctype(self, name: str) -> DocTypeInfo:
        if name in self._cache:
            return self._cache[name]
        meta = self.frappe.get_meta(name)
        fields = tuple(
            FieldInfo(
                fieldname=str(getattr(df, "fieldname", "") or ""),
                fieldtype=str(getattr(df, "fieldtype", "") or ""),
                label=str(getattr(df, "label", "") or ""),
                options=str(getattr(df, "options", "") or ""),
                required=bool(getattr(df, "reqd", 0)),
                read_only=bool(getattr(df, "read_only", 0)),
                hidden=bool(getattr(df, "hidden", 0)),
                default=getattr(df, "default", None),
                fetch_from=str(getattr(df, "fetch_from", "") or ""),
                depends_on=str(getattr(df, "depends_on", "") or ""),
                mandatory_depends_on=str(getattr(df, "mandatory_depends_on", "") or ""),
                set_only_once=bool(getattr(df, "set_only_once", 0)),
                precision=(
                    int(df.precision) if getattr(df, "precision", None) not in (None, "") else None
                ),
                length=(int(df.length) if getattr(df, "length", None) not in (None, "") else None),
                in_list_view=bool(getattr(df, "in_list_view", 0)),
                unique=bool(getattr(df, "unique", 0)),
                link_filters=str(getattr(df, "link_filters", "") or ""),
                ignore_user_permissions=bool(getattr(df, "ignore_user_permissions", 0)),
            )
            for df in (getattr(meta, "fields", None) or [])
            if getattr(df, "fieldname", None)
        )
        module = str(getattr(meta, "module", "") or "")
        app_name = str(getattr(meta, "app", "") or "")
        if not app_name and module:
            get_module_app = getattr(self.frappe, "get_module_app", None)
            if callable(get_module_app):
                try:
                    app_name = str(get_module_app(module) or "")
                except Exception:
                    app_name = ""
        if not app_name and module:
            # Module Def is the site-level source of module-to-app ownership.
            # Keep this as a fallback because some Frappe versions do not expose
            # app ownership directly on the Meta object.
            try:
                module_defs = self.frappe.get_all(
                    "Module Def",
                    filters={"module_name": module},
                    fields=["app_name"],
                    limit_page_length=1,
                )
                if module_defs:
                    module_def = module_defs[0]
                    app_name = str(
                        module_def.get("app_name", "")
                        if isinstance(module_def, dict)
                        else getattr(module_def, "app_name", "")
                    )
            except Exception:
                app_name = ""
        info = DocTypeInfo(
            name=name,
            module=module,
            istable=bool(getattr(meta, "istable", 0)),
            issingle=bool(getattr(meta, "issingle", 0)),
            is_submittable=bool(getattr(meta, "is_submittable", 0)),
            is_tree=bool(getattr(meta, "is_tree", 0)),
            is_virtual=bool(getattr(meta, "is_virtual", 0)),
            autoname=str(getattr(meta, "autoname", "") or ""),
            fields=fields,
            app=app_name,
            custom=bool(getattr(meta, "custom", 0)),
            allow_rename=bool(getattr(meta, "allow_rename", 0)),
            track_changes=bool(getattr(meta, "track_changes", 0)),
        )
        self._cache[name] = info
        return info

    def invalidate(self, doctype: str | None = None) -> None:
        if doctype is None:
            self._cache.clear()
        else:
            self._cache.pop(doctype, None)
