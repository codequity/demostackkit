# Dynamic DocType discovery

DemoStackKit's dynamic discovery package is an additive foundation alongside
the existing industry seeders.

## Current capabilities

- Discover DocTypes and field metadata from a connected Frappe site.
- Cache and explicitly invalidate metadata.
- Discover recursive Link, Dynamic Link, Table and Table MultiSelect edges.
- Include child DocType metadata without treating child rows as standalone
  documents.
- Classify structural DocType kinds with app-extensible rules.
- Produce dependency-first execution groups and retain cycles as strongly
  connected groups for staged creation.
- Generate deterministic candidate values for common scalar field types and
  report unsupported/context-dependent fields explicitly.

## Important execution boundary

Discovery is not document creation. The planner identifies DocTypes and
relationships; it does not claim that every Link target must be newly created.
A future executor must reuse valid existing records, generate missing records,
and create documents through Frappe document APIs and controller lifecycle
methods. Dynamic Links require runtime resolution from their controlling field.
Child tables must be generated as rows on their parent document.

Likewise, generic field candidates are not a guarantee of business validity.
Currency, account, warehouse, tax, date, status and workflow fields need
scenario-aware strategies. Unsupported fields must be surfaced in coverage
reports rather than silently left empty.

## Example

```python
import frappe
from demostackkit.seeder.dynamic import DocTypeDiscovery, FrappeMetadataProvider

provider = FrappeMetadataProvider(frappe)
result = DocTypeDiscovery(provider).discover(["Sales Order"])

for group in result.plan.ordered_groups:
    print(group)
```

Groups are dependency-first. A group containing multiple DocTypes is cyclic
and needs a staged creation/update strategy.
