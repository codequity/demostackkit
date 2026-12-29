# Dynamic DocType Engine: ERPNext compatibility notes

This document records the ERPNext controller and metadata patterns used by the
dynamic engine. The upstream source paths below were checked against the
`frappe/erpnext` `develop` branch while implementing the analyzer and strategies.

## Metadata and execution invariants

- A Frappe DocType is the model/view/controller metadata unit. Runtime metadata
  should be read through `frappe.get_meta()`, because it includes Custom Fields
  and Property Setters. The analyzer therefore reads the connected site's
  metadata rather than relying only on checked-in JSON.
- Child DocTypes are embedded rows owned by a parent document. They must be
  generated as parent child-table values, not inserted as standalone records.
- Dynamic Link values are controlled by another field on the same document.
  The controller field must be resolved first, regardless of field order.
- `Document.insert()` invokes controller hooks and validation. The gateway
  deliberately uses `ignore_permissions=True` only; it does not use
  `ignore_mandatory` or `ignore_links`.
- Reverse Dynamic Link relationships such as Address/Contact `links` are
  associations. They are visible in inspection but never create Address or
  Contact records just because a Customer is being seeded.

## ERPNext documents reviewed

| DocType | Source reviewed | Generation implication |
|---|---|---|
| Customer | `selling/doctype/customer/customer.json`, `customer.py` | Customer Group, when supplied, must be a non-group. Primary Contact/Address are controller-managed associations; do not reverse-create them. Party accounts and credit limits need company/account context. |
| Supplier | `buying/doctype/supplier/supplier.py` | Supplier Group, when supplied, must be a non-group. Internal supplier fields and primary contact/address links have controller invariants. |
| Item | `stock/doctype/item/item.json`, `item.py` | Item Group and Stock UOM are required; UOM conversion and item defaults are validated. Generic strategy creates non-stock masters to avoid inventory side effects. |
| Sales Order | `selling/doctype/sales_order/sales_order.json`, `sales_order.py` | Transaction requires coherent customer, company, dates, items, pricing, taxes, and delivery context. Must use a selling strategy and valid masters. |
| Purchase Order | `buying/doctype/purchase_order/purchase_order.json`, `purchase_order.py` | Requires coherent supplier, company, dates, items, pricing, taxes, and warehouse context. Must use a buying strategy. |
| Account / Company | `accounts/doctype/account/account.py`, `accounts/doctype/company/company.py` | Tree, company, account type, currency, and parent-account invariants make arbitrary field generation unsafe. |
| BOM | `manufacturing/doctype/bom/bom.py` | Item, quantity, component rows, operations, and active/default semantics must agree. Use a manufacturing strategy. |
| Work Order | `manufacturing/doctype/work_order/work_order.py` | Requires a valid production BOM, production item, company, warehouse and operation context. Never submit a generic Work Order. |

## Built-in strategy boundary

The built-in ERPNext registry currently supplies conservative defaults only for
Customer, Supplier, and Item masters. The Item strategy defaults to a non-stock
item so it does not silently create stock ledger effects. Explicit caller
overrides take precedence.

By default, the executor refuses to generate submittable ERPNext documents in
Accounts, Assets, Buying, Manufacturing, Selling, Stock, and Subcontracting
unless a strategy is registered for that DocType. This prevents a random set of
mandatory-looking values from being mistaken for a valid transaction. The guard
can be disabled explicitly through `ExecutionPolicy`, but production seeding
should normally keep it enabled.

Sales, Purchase, Accounting, Inventory, Asset, and Manufacturing transactions
must use a domain strategy that declares prerequisites, creates coherent child
rows, and validates the business invariants before Frappe's own controller
validation. A metadata-only generic generator must not claim those transactions
are valid merely because all mandatory fields have strings or numbers.

## Recommended validation sequence

1. Inspect the live site and installed apps.
2. Review field diagnostics, Link filters, child schemas, Dynamic Link controllers,
   and reverse associations.
3. Resolve required static Link prerequisites only; use strategy dependencies
   for business prerequisites not represented by mandatory metadata.
4. Generate candidates and child rows.
5. Run strategy validation.
6. Call normal Frappe `insert()` / `submit()` so controller validation remains
   enabled.
7. Verify persisted documents and produce a field/DocType coverage report.
8. Run site-specific smoke tests for each enabled ERPNext module and custom app.

## Commands

```bash
demostackkit inspect doctypes --site <site>
demostackkit inspect doctypes --site <site> --app erpnext
demostackkit inspect doctype Customer --site <site>
demostackkit seed-dynamic --config examples/dynamic-doctypes.yaml --site <site> --dry-run
```

The inspection commands are read-only. A single-DocType report includes field
labels, types, defaults, conditional requirements, static Link filters, Dynamic
Link controllers, child-table targets, dependency edges, reverse associations,
and warnings. Dry-run output includes both the complete discovery view and the
restricted executable prerequisite plan.
