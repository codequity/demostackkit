# Dynamic DocType Engine — implementation and test guide

This guide covers the metadata-driven engine and its DocType-count CLI. The engine and the new `launch` workflow do not require an industry slug or scenario definition. Legacy industry commands remain available separately for existing users.

## What is included

- Runtime DocType and field metadata discovery from the installed Frappe site.
- Recursive dependency graph discovery for Link, Dynamic Link, Table and Table MultiSelect fields, including cycle grouping.
- Structural DocType classification and deterministic scalar value generation.
- Adapter-based document creation through Frappe's document API.
- Existing Link reuse, optional Link auto-creation, Dynamic Link resolution, nested child-table row generation and per-DocType strategies.
- Insert/submit lifecycle hooks; controller validation is not bypassed.
- A field and DocType coverage report with strict mode.

## Minimal app-driven configuration

A scenario is not required. The simplest app-driven configuration is:

```yaml
site:
  name: app-demo.localhost

company:
  name: App Demo Manufacturing Private Limited
  abbr: ADMO
  currency: INR
  country: India

apps:
  - erpnext
```

Run with `demostackkit launch --config examples/app-demo.yaml`. The engine discovers app-owned standalone business DocTypes from live metadata. Child tables, Single/virtual DocTypes, framework internals and site configuration are excluded. Submittable DocTypes are selected only when a registered strategy supports them, and submission remains disabled by default. The default is 50 records per eligible DocType.

Optionally narrow discovery with a module list:

```yaml
apps:
  - erpnext
modules:
  - Selling
  - Stock
records_per_doctype: 20
```

A named `scenario` remains an optional preset for industry-specific field values and coordinated workflows; it is no longer required for app-based generation.

## One-command generic ERPNext setup

The new `launch` command starts the shared Docker Compose services, creates a fresh Frappe site, installs ERPNext, runs the ERPNext setup wizard to create the configured company, migrates the site, and runs the dynamic DocType engine. It does not select an industry, load an industry package, or call legacy static seeders.

Edit `examples/dynamic-doctypes.yaml`:

```yaml
site:
  name: demostackkit-demo.localhost
  timezone: Asia/Kolkata
  admin_password: admin

company:
  name: DemoStackKit Trading Private Limited
  abbr: DSK
  currency: INR
  country: India
  fiscal_year_start: "04-01"

doc_types:
  Customer: 30
  Supplier: 12
  Item: 50
  Sales Order: 20
```

From the repository root, run:

```bash
demostackkit launch --config examples/dynamic-doctypes.yaml
```

Open the configured site, for example `http://demostackkit-demo.localhost`, and sign in with `Administrator` and the configured `site.admin_password`.

Validate the configuration without starting Docker or creating a site:

```bash
demostackkit launch --config examples/dynamic-doctypes.yaml --dry-run
```

Options:
- `--config, -c`: YAML file containing `site`, `company`, and either `apps` or `doc_types` (required).
- `--dry-run`: validate and display the plan without starting containers.
- `--seed`: deterministic random seed.
- `--submit`: submit submittable documents. Off by default; submission can post stock/accounting ledger entries.

The first launch creates `infra/.env` from `infra/.env.example` if it is missing. It starts the existing shared Compose stack and waits for the backend healthcheck. The site name must end in `.localhost` because that is the host-routing convention in the bundled Traefik configuration. The command does not delete an existing site. If a site with the configured name already exists and is fully initialized, the site setup step is reused and the configured seeding step runs again; choose a new site name for a clean site.

The dynamic package is copied from the host checkout into the backend container for the duration of the command, so users do not need to install DemostackKit separately inside the Frappe image.

### Database client compatibility preflight

The bundled Compose stack currently uses MariaDB 10.6. Newer MariaDB clients shipped in recent Frappe v16 images enable TLS by default. The stack mounts `infra/frappe-my.cnf` into the Frappe containers' system-wide MariaDB client configuration directory and sets `skip-ssl` for this local Docker network.

Before creating or recreating a site, DemostackKit checks the actual client defaults using `mariadb --print-defaults` (or `mysql --print-defaults`). If `--skip-ssl` is not present, site creation stops before the database operation and reports that the Frappe containers need to be recreated. It does not silently continue into a broken `bench new-site`.

If you are upgrading an existing checkout, pull the Compose change and run `demostackkit launch` again. Docker Compose detects the changed volume mount and recreates the affected Frappe containers. The preflight confirms that the option file is actually loaded.

## Standalone DocType-count seeding

When a Frappe site already exists, run only the seeding step:

```bash
demostackkit seed-dynamic \
  --config examples/dynamic-doctypes.yaml \
  --site demostackkit-demo.localhost \
  --dry-run
```

Generate the requested documents:

```bash
demostackkit seed-dynamic \
  --config examples/dynamic-doctypes.yaml \
  --site demostackkit-demo.localhost
```

The count applies to each configured root DocType. For example, `Customer: 30` requests 30 Customer documents. Link and child-table dependencies are discovered from the connected site's metadata; linked records are reused when available or recursively created when needed. Dependencies do not receive independent requested counts unless they also appear in `doc_types`.

## Important semantics and limitations

This is a generic metadata-driven engine, not a universal ERPNext business process simulator. ERPNext controllers impose domain rules that cannot be inferred from field metadata alone. For reliable business data, provide DocType strategies for accounting dimensions, taxes, warehouses, UOM conversions, currencies, workflow states, stock ledgers, BOMs and other domain-specific invariants.

Dynamic Links resolve from the controlling field value. If the referenced record does not exist, the engine reports an unresolved required field rather than guessing a target DocType. Required Link fields can auto-create target masters if no existing record is found; production deployments should provide valid company and app-specific field values and may disable this by supplying a link resolver.

Cyclic dependencies are grouped by the planner. The executor can reuse existing records to break cycles, but it does not implement a universal two-phase update for every possible controller/DocType cycle. Configure existing records or explicit strategies for those cases.

A field is considered covered only when a value is present in the document payload. Hidden, read-only and layout-only fields are excluded. A 100% Python test coverage target is not the same as 100% business field coverage. Strict coverage fails on missing required values, execution errors or undiscovered DocTypes not marked complete.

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

The 100% command gates statement and branch coverage for the complete `demostackkit.seeder.dynamic` package, including metadata, discovery, generation, execution, orchestration and coverage reporting. It is not a claim that every supported Frappe/ERPNext release has passed. Unit tests use fakes and do not replace integration testing against a real Frappe site.

## Frappe-site smoke test

1. Start an ERPNext site with the target apps installed.
2. Open a bench console or a connected Python process where `frappe.init()` and `frappe.connect()` have already succeeded.
3. Construct the provider and gateway and choose DocTypes appropriate to the installed apps:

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
5. Add per-DocType strategies and existing-record filters for your data requirements.
6. Test transactions in a disposable site first. Submitted ERPNext documents can create stock/accounting ledger effects; do not run against production.

## Test coverage meaning

The Python coverage gate measures executed statements and branches in the dynamic engine package. It does not prove every installed app's DocTypes, custom fields, workflows, accounting rules or stock invariants are valid. Use the Frappe-site smoke test and app-specific integration tests for those guarantees.
