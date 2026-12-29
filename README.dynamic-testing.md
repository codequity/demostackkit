# Dynamic DocType Engine — implementation and test guide

This guide covers the metadata-driven engine on branch
`feat/full-dynamic-doctype-engine`. It is additive: existing industry seeders
and their execution order are unchanged.

## What is included

- Runtime DocType and field metadata discovery from the installed Frappe site.
- Recursive dependency graph discovery for Link, Dynamic Link, Table and
  Table MultiSelect fields, including cycle grouping.
- Structural DocType classification and deterministic scalar value generation.
- Adapter-based document creation through Frappe's document API.
- Existing Link reuse, optional Link auto-creation, Dynamic Link resolution,
  nested child-table row generation and per-DocType scenario strategies.
- Insert/submit lifecycle hooks; controller validation is not bypassed.
- A field and DocType coverage report with strict mode.

## Important semantics and limitations

This is a generic engine, not a universal ERPNext business process simulator.
ERPNext controllers impose domain rules that cannot be inferred from field
metadata alone. For reliable industry data, provide scenario strategies for
accounting dimensions, taxes, warehouses, UOM conversions, currencies,
workflow states, stock ledgers, BOMs and other domain-specific invariants.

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

The 100% command gates statement and branch coverage for the new execution,
engine orchestration and coverage-report modules. The metadata/discovery
foundation has its own unit tests but is not included in this strict 100% gate.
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
    industry="food_processing",
    scenario="procurement_and_production",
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

## Test coverage meaning

The Python coverage gate measures executed statements and branches in the
dynamic engine package. It does not prove every installed app's DocTypes,
custom fields, workflows, accounting rules or stock invariants are valid.
Use the Frappe-site smoke test and scenario-specific integration tests for
those guarantees.
