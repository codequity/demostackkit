# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Quick Commands

```bash
# Run unit tests (REQUIRED before declaring any change complete)
make test-unit
# or: uv run pytest tests/unit/ -v --tb=short

# Run linting (REQUIRED before PR)
make lint
# or: ruff check demostackkit/ tests/

# Run a single test
uv run pytest tests/unit/test_sales_invoices.py -v

# Seed a specific industry
source venv/bin/activate && demostackkit up food_processing

# Re-run seeders (master, transactions, or all)
demostackkit seed food_processing
demostackkit seed food_processing --phase master
demostackkit seed food_processing --phase transactions

# Full deterministic reset
demostackkit reset food_processing

# Validate industry config
demostackkit validate food_processing

# Create new industry scaffold
make new-industry SLUG=furniture

# Run food processing specific tests
python -m pytest tests/unit/test_food_processing_completeness.py -v
```

## Architecture Overview

**DemoStackKit** creates industry-specific ERPNext demo environments. The key architectural pattern:

```
Infrastructure (MariaDB, Redis, Traefik)
        ↓
ERPNext / Frappe (shared, multi-site)
        ↓
Industry Package (food_processing/, garment/, chemical/, ...)
        ↓
Master Data Seeders (idempotent) → Transaction Seeders (deterministic random)
```

### Seeder Architecture

- **Base classes**: `demostackkit/seeder/base.py` → `BaseMasterSeeder`, `BaseTransactionSeeder`
- **Shared seeders** (`demostackkit/seeders/`): Run for every industry that meets module/volume gates
- **Industry seeders** (`industries/<slug>/seeders/`): Industry-specific items, BOMs, quality parameters
- **Loader**: `demostackkit/seeder/loader.py` auto-discovers and merges both sets

### Key Implementation Patterns (CRITICAL - Learned from Fixes)

1. **Script generation, not API calls**: Each seeder builds a Python script string with JSON-embedded input data, runs it via `docker exec` inside the ERPNext backend container (`BaseSeeder._exec`). Uses real `frappe`/`erpnext` modules directly.

2. **Deterministic randomness**: Every seeder uses `self.ctx.random` (seeded `random.Random` from `industry.yaml`'s `seed.random_seed`), never Python's global `random` module.

3. **Cross-seeder handoff**: `SeedContext.cache_set()` / `cache_get()` passes data between seeders in the same run.

4. **State distribution**: Transactional documents use equal distribution across all valid ERPNext statuses for each DocType (not 30/30/40). Implemented via `rng.choices(list(status_weights.keys()), weights=list(status_weights.values()), k=1)[0]`.

5. **f-string escaping in generated scripts**: Use `{{` and `}}` for literal braces. Dictionary literals with quotes/colons inside f-strings cause `ValueError: Invalid format specifier` — pass via `json.dumps()` payload or extract to variables.

6. **Status weights via payload**: Never reference host-side global variables (e.g., `_POS_INVOICE_STATUS_WEIGHTS`, `_TASK_STATUS_WEIGHTS`, `_TIMESHEET_STATUS_WEIGHTS`) inside generated scripts. Pass `status_weights` through JSON payload.

7. **Cache output markers**: Use stdout markers like `DSK_PURCHASE_INVOICES::` to export data for downstream seeders.

## Project Structure

```
demostackkit/
├── demostackkit/          # Python package (CLI + framework)
│   ├── cli/               # Typer commands
│   ├── core/              # Config, discovery, exceptions
│   ├── seeder/            # BaseSeeder, runner, loader
│   ├── seeders/           # Shared seeders run for every industry
│   ├── erpnext/           # bench CLI wrapper
│   └── docker/            # compose runner, builder
├── industries/
│   ├── _template/         # Copy to add a new industry
│   ├── food_processing/   # Food Processing industry
│   ├── garment/           # Garment Manufacturing
│   └── ...
├── infra/
│   └── docker-compose.yml # Master compose (shared infra + profiles)
├── tests/
│   └── unit/              # Unit tests
└── docs/
```

## Food Processing Industry

Located at `industries/food_processing/` with:
- `industry.yaml` — configuration (modules, volumes, seed, company info)
- `seeders/01_master/` — master data seeders (items, BOMs, warehouses, etc.)
- `seeders/02_transactions/` — transactional seeders (orders, receipts, invoices, etc.)
- CSV data files under `seeders/data/`

### Key Fixes Implemented (Reference for Future Work)

- **Equal status distribution** across all valid ERPNext statuses per DocType (draft, submitted, cancelled, etc. — not 30/30/40)
- **Landed Cost Voucher seeder** (`19_landed_cost_voucher.py`) linking to submitted Purchase Receipts/Invoices with dynamic expense account querying
- **POS Profile fixes**: `validate_stock_on_save = 0`, `update_stock = 1`, bank account fallback to "Cash - {abbr}"
- **f-string escaping fixes** across seeders (Task, Timesheet, Landed Cost Voucher, Quotation, Asset Repair) — use `{{kw_title}}` pattern for variables inside generated f-strings
- **Status weights passed via JSON payload** instead of referencing host globals (fixes `NameError` in generated scripts)
- **Cache output for `purchase_invoice_names`** in PurchaseInvoiceSeeder to support downstream seeders
- **Guard clauses** for edge cases (e.g., `randint` ValueError when insufficient receipt items)

## Testing Requirements (MANDATORY)

Per AGENTS.md: **Always run `make test-unit` before declaring any change complete.** 
- If you add/change seeder logic, add/update a test in `tests/unit/` that exercises actual behavior (see `tests/unit/test_sales_invoices.py` for example of executing generated scripts against faked ERPNext stand-ins).
- Run `make lint` before PR.

## Virtual Environment

The project uses a venv at `~/src/demostackkit/venv`. Activate with:
```bash
source venv/bin/activate
```

## Auto-run Configuration

`.claude/settings.local.json` has a `SessionStart` hook that auto-runs `demostackkit up food_processing` on session start.

## Skills

Project-specific skills in `.claude/skills/food_processing_skills.json`:
- `food_processing_seeder_debug` — debug seeder issues, check test coverage
- `food_processing_validate` — validate industry config and seeder source correctness
- `food_processing_up` — start food processing demo environment
- `food_processing_seed` — re-run seeders (master/transactions/all)
- `food_processing_reset` — full deterministic reset
- `food_processing_test` — run all unit tests and linting
- `food_processing_new_seeder` — list existing seeders for reference

## Common Debugging Patterns

When seeder fails:
1. Check `docker logs demostackkit-backend-1` for ERPNext errors
2. Run `demostackkit seed food_processing --phase transactions` to isolate
3. Look for f-string escaping issues: `ValueError: Invalid format specifier` or `NameError` for host variables
4. Verify cache keys match between seeders (e.g., `purchase_receipts` vs `purchase_receipt_names`)
5. Check status weights dict keys match valid ERPNext DocStatus values