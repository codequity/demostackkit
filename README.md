## Dynamic DocType Engine (M1–M8)

The dynamic engine is an opt-in metadata and generation foundation. It does not
replace the hand-authored industry seeders: those remain the production path
until an industry-specific dynamic strategy has been validated against a live
ERPNext site.

### Inspect schema and dependency order

With the target industry's ERPNext backend running:

```bash
demostackkit engine inspect garment Customer
demostackkit engine plan garment Customer Supplier Item "Sales Order"
```

The inspector reads installed Frappe metadata. The dependency planner orders
selected DocTypes by Link-field prerequisites and reports dependencies outside
the selected set. Child Table fields are represented in the schema but are
not treated as separate parent prerequisites.

### Generation strategies

`MasterDataStrategy` generates conservative field candidates from DocType
metadata. Required Link fields are resolved only from supplied reference
values; missing references are returned in `_unresolved_required_links`.
Never insert a generated payload with unresolved links. The transaction
strategy can attach child-row payloads by child DocType.

These strategies are intentionally conservative: ERPNext controllers, custom
mandatory fields, naming rules, permissions, and business validations still
need to be exercised by a live-site integration test before a strategy is
enabled for a particular DocType.

### Manifest and cleanup

A `SeedManifest` records the DocType, document name, phase and seed key for
each generated record. Save manifests under a site/industry-specific path and
retain them with the demo environment.

Cleanup is dry-run by default:

```bash
demostackkit engine cleanup .demostackkit/seed-manifest.json
demostackkit engine cleanup .demostackkit/seed-manifest.json --execute
```

Only documents listed in the manifest are targeted. Review the dry-run output
before using `--execute`; deletion can be irreversible.

### Integration tests

```bash
pytest tests/integration/ -v -m integration
```

Live ERPNext CLI seeding tests remain opt-in and require the backend stack:

```bash
demostackkit up garment
DSK_E2E=1 pytest tests/e2e/ -v -m e2e
```
