# Dynamic DocType Engine — implementation and test guide

This guide covers the metadata-driven engine and its DocType-count CLI. The dynamic engine is independent of industry packages and scenario definitions; existing static industry seeders remain available separately.

## What is included

- Runtime DocType and field metadata discovery from the installed Frappe site.
- Recursive dependency graph discovery for Link, Dynamic Link, Table and
  Table MultiSelect fields, including cycle grouping.
- Structural DocType classification and deterministic scalar value generation.
- Adapter-based document creation through Frappe's document API.
- Existing Link reuse, optional Link auto-creation, Dynamic Link resolution,
  nested child-table row generation and per-DocType strategies.
- Insert/submit lifecycle hooks; controller validation is not bypassed.
- A field and DocType coverage report with strict mode.

## Important semantics and limitations

This is a generic engine, not a universal ERPNext business process simulator.
ERPNext controllers impose domain rules that cannot be inferred from field
metadata alone. For reliable business data, provide DocType strategies for accounting dimensions, taxes, warehouses, UOM conversions, currencies, workflow states, stock ledgers, BOMs and other domain-specific invariants.

Dynamic Links resolve from the controlling field value. If the referenced
record does not exist, the engine reports an unresolved required field rather
than guessing a target DocType. Required Link fields can auto-create target
masters if no existing record is found; production deployments should provide
valid company and scenario overrides and may disable this by supplying a
link resolver.

Cyclic dependencies are grouped by the planner. The executor can reuse
existing records to break cycles, but it does not implement a universal
two-phase update for every possible controller/DocType cycle. Configure
existing records or explicit strategies for those cases.

A field is considered covered only when a value is present in the document
payload. Hidden, read-only and layout-only fields are excluded. A 100% Python
test coverage target is not the same as 100% business field coverage. Strict
coverage fails on missing required values, execution errors or undiscovered
DocTypes not marked complete.

## Quick test (no Frappe or Docker)

Use Python 3.10+:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest tests/unit/test_dynamic_doctype_engine.py -q
```

Run the complete unit suite:

```bash
make test-unit
```

Run coverage for the dynamic engine:

```bash
python -m pytest tests/unit/test_dynamic_doctype_discovery.py tests/unit/test_dynamic_doctype_engine.py \
  --cov=demostackkit.seeder.dynamic --cov-branch --cov-report=term-missing \
  --cov-fail-under=100
```

The 100% command gates statement and branch coverage for the complete
`demostackkit.seeder.dynamic` package, including metadata, discovery, generation,
execution, orchestration and coverage reporting.
The gate is not a claim that every supported Frappe/ERPNext release has passed. The unit tests use fakes and do not replace
integration testing against a real Frappe site.

## Frappe-site smoke test

1. Start an ERPNext site with the target apps installed.
2. Open a bench console or a connected Python process where `frappe.init()`
   and `frappe.connect()` have already succeeded.
3. Construct the provider and gateway and choose DocTypes appropriate to the
   installed apps:

```python
import random
import frappe
from demostackkit.seeder.dynamic.engine import DynamicDemoDataEngine
from demostackkit.seeder.dynamic.executor import DynamicDocumentExecutor, FrappeDocumentGateway
from demostackkit.seeder.dynamic.field_generator import GenerationContext
from demostackkit.seeder.dynamic.metadata import FrappeMetadataProvider

provider = FrappeMetadataProvider(frappe)
gateway = FrappeDocumentGateway(frappe)
executor = DynamicDocumentExecutor(provider, gateway)
engine = DynamicDemoDataEngine(provider, executor)

context = GenerationContext(
    rng=random.Random(2027),
    company="Your Demo Company",
)
result = engine.run(
    ["Customer", "Supplier", "Item"],
    context,
    strict_coverage=False,
)
print(result.coverage.as_dict())
```

4. Review the report before enabling strict mode.
5. Add per-DocType strategies and existing-record filters for your scenario.
6. Test transactions in a disposable site first. Submitted ERPNext documents
   can create stock/accounting ledger effects; do not run against production.

## CLI usage: configure DocType counts

The CLI is driven by a YAML input file. Configure the exact number of root documents for each DocType; the engine discovers Link, Dynamic Link and child table dependencies from the installed site metadata and creates linked documents as needed.

Create `dynamic-demo.yaml`:

```yaml
doc_types:
  Customer: 30
  Supplier: 12
  Item: 50
  Sales Order: 20
```

Run dependency discovery first:

```bash
demostackkit seed-dynamic \
  --config dynamic-demo.yaml \
  --site food-processing.local \
  --dry-run
```

Generate the requested documents:

```bash
demostackkit seed-dynamic \
  --config dynamic-demo.yaml \
  --site food-processing.local
```

The count applies to each configured root DocType. For example, `Customer: 30` requests 30 Customer documents. Their required Link dependencies are reused when existing records are available or created recursively when missing. Dependencies are not assigned independent requested counts unless they also appear in `doc_types`.

Options:
- `--config, -c`: YAML input file with a `doc_types` mapping (required).
- `--site`: target Frappe site name (required).
- `--dry-run`: print the dependency plan without creating documents.
- `--submit`: submit submittable documents. Off by default; submission can post stock/accounting ledger entries, so use only on a disposable test site.
- `--seed`: deterministic random seed.
- `--container` and `--bench-path`: override the backend container and bench path.

DocType names are resolved case-insensitively against installed DocTypes. Counts must be positive integers. Child tables, Single DocTypes and virtual DocTypes cannot be configured as standalone roots.

The CLI does not require an industry slug, scenario name, or all-DocTypes switch. The config is the source of truth for which documents to create and how many. The metadata graph supplies their dependencies. ERPNext business rules still apply: some DocTypes require app-specific values and strategies for company, accounts, warehouses, taxes, UOMs, workflows or other invariants. Review failures and run against a disposable site first.

## Test coverage meaning

The Python coverage gate measures executed statements and branches in the
dynamic engine package. It does not prove every installed app's DocTypes,
custom fields, workflows, accounting rules or stock invariants are valid.
Use the Frappe-site smoke test and scenario-specific integration tests for
those guarantees.
