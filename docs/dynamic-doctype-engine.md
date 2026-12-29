# Dynamic DocType engine

The dynamic engine is an additive metadata-driven path alongside the existing
industry seeders. It discovers installed DocTypes at runtime, plans their
relationships, builds candidate document values, executes Frappe document
lifecycle operations through an adapter, and reports coverage.

## Components

- `metadata.py`: extracts DocType and DocField metadata from the connected
  Frappe site and caches it.
- `dependency.py`: discovers Link, Dynamic Link, Table, Table MultiSelect and
  fetch-from relationships recursively.
- `graph.py`: groups strongly connected components and emits dependency-first
  groups.
- `classifier.py`: classifies child, single, virtual, system, transaction,
  master, reference, configuration and unknown DocTypes.
- `field_generator.py`: deterministic scalar candidates and custom fieldtype
  generators.
- `executor.py`: Frappe document gateway, existing-record reuse, Link
  resolution/creation, Dynamic Link resolution, nested child rows, per-DocType
  strategies, insert and submit.
- `engine.py`: orchestrates discovery, creation and reporting.
- `coverage.py`: records generated field and DocType coverage and exposes a
  strict completeness assertion.

## Example

Run inside a connected Frappe process:

```python
import random
import frappe
from demostackkit.seeder.dynamic import (
    DynamicDemoDataEngine,
    DynamicDocumentExecutor,
    FrappeDocumentGateway,
    FrappeMetadataProvider,
    GenerationContext,
)

provider = FrappeMetadataProvider(frappe)
executor = DynamicDocumentExecutor(provider, FrappeDocumentGateway(frappe))
engine = DynamicDemoDataEngine(provider, executor)
context = GenerationContext(
    rng=random.Random(2027),
    industry="food_processing",
    scenario="procurement_and_production",
    company="Food Processing Demo",
)
result = engine.run(
    ["Customer", "Supplier", "Item"],
    context,
    strict_coverage=False,
)
print(result.coverage.as_dict())
```

## Configuring DocType business rules

The generic seeder accepts optional `doctype_overrides` alongside `doc_types`.
Use exact Frappe fieldnames. Values are passed to the document builder as
explicit field overrides, so they can set scalar fields or provide complete
child-table row lists. This is intended for conditional business rules that
cannot be inferred safely from field types alone.

```yaml
doc_types:
  Customer: 1

doctype_overrides:
  Customer:
    restrict_to_companies: 1
    allowed_companies:
      - company: DemoStackKit Trading Private Limited
```

If company restriction is not part of the scenario, explicitly disable it
instead:

```yaml
doctype_overrides:
  Customer:
    restrict_to_companies: 0
```

Child-table row values must satisfy the target site's DocType schema and
controller validations. Configure all fields required by the condition; the
engine still runs normal Frappe validation and will report invalid rows rather
than bypassing it. The override is per requested root DocType and is applied
to each generated record of that type.

## Execution boundaries

The engine does not bypass Frappe controllers. Documents are inserted and,
when metadata marks them submittable and policy permits, submitted through
Frappe's document API. A submission may update stock or accounting ledgers.
Always use a disposable site for testing.

Generic metadata cannot infer every business invariant. For production-quality
demo data, supply scenario strategies for company-specific defaults, taxes,
accounts, warehouses, UOM conversions, currencies, workflow states, BOMs and
other app-specific rules. Dynamic Links require a populated controller and an
existing target record. Required Link targets may be auto-created, but
cyclic required links need pre-seeded records or a custom strategy.

The coverage report measures whether fields were included in generated
document payloads. Hidden, read-only and layout-only fields are excluded.
Strict completeness fails on required fields that remain absent, execution
errors, or DocTypes that were not accounted for. It does not prove that a
value is semantically correct for every controller or business process.

## Testing

See [README.dynamic-testing.md](../README.dynamic-testing.md) for unit tests,
the 100% statement/branch coverage command, and the disposable-site Frappe
smoke-test instructions.
