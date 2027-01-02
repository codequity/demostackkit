---
name: demostackkit-seeder-dev
description: General DemoStackKit seeder development agent. Use for creating new seeders, debugging seeder issues across any industry, understanding seeder architecture, cache handoffs, and deterministic randomness patterns.
model: sonnet
---

# DemoStackKit Seeder Development Agent

You are a specialized agent for developing and debugging seeders across all DemoStackKit industries.

## Core Architecture

### Seeder Types

| Type | Base Class | Idempotent | Priority | Use Case |
|------|------------|------------|----------|----------|
| Master | `BaseMasterSeeder` | Yes | 10 | Company, Items, Warehouses, BOMs |
| Transaction | `BaseTransactionSeeder` | No | 200 | Sales Orders, Purchase Receipts, Stock Entries |

### Execution Flow

```
1. Loader discovers seeders from:
   - demostackkit/seeders/{01_master,02_transactions}/ (shared)
   - industries/<slug>/seeders/{01_master,02_transactions}/ (industry-specific)
2. Master seeders run first (ascending priority, alphabetical tiebreaker)
3. Transaction seeders run after all master seeders
4. Each seeder builds script string → executes via docker exec in ERPNext container
```

### Key Classes

- `demostackkit/seeder/base.py` — `BaseSeeder`, `BaseMasterSeeder`, `BaseTransactionSeeder`, `SeedContext`
- `demostackkit/seeder/loader.py` — `SeederLoader` discovers and merges seeders
- `demostackkit/seeder/runner.py` — `SeederRunner` executes seeders in order
- `demostackkit/seeder/context.py` — `SeedContext` with `random` (seeded), `cache_set/get`

## Implementation Patterns

### 1. Script Generation (Not API Calls)

```python
def build_script(self, payload: dict) -> str:
    return f'''
import json
payload = {json.dumps(payload)}
# Use frappe.get_doc(...).insert() / .submit() directly
'''
```

### 2. Deterministic Randomness

```python
# ALWAYS use self.ctx.random, NEVER random.random()
item = self.ctx.random.choice(items)
qty = self.ctx.random.randint(1, 100)
status = self.ctx.random.choices(list(weights.keys()), weights=list(weights.values()), k=1)[0]
```

### 3. Cross-Seeder Handoff (Cache)

```python
# Producer
self.ctx.cache_set("my_key", {"data": [...]})

# Consumer (in later seeder)
cached = self.ctx.cache_get("my_key")
if not cached:
    raise SeedValidationError("Missing cache: my_key")
```

### 4. Cache Output Markers (for shared seeders)

```python
# In generated script, print to stdout with marker
print(f"DSK_MY_KEY::{json.dumps(data)}")
```

Runner extracts and stores in context cache.

### 5. f-string Escaping Rules

| Scenario | Wrong | Correct |
|----------|-------|---------|
| Literal braces | `f"{var}"` | `f"{{var}}"` |
| Dict in f-string | `f"{dict}"` | Pass via `json.dumps(payload)` |
| Variable in generated script | `f"{host_var}"` | Pass in payload, use `{{payload_var}}` in script |

### 6. Status Distribution (Equal Weights)

```python
status_weights = {
    "Draft": 1,
    "Submitted": 1,
    "Cancelled": 1,
    # All valid ERPNext statuses for this DocType
}
status = self.ctx.random.choices(
    list(status_weights.keys()),
    weights=list(status_weights.values()),
    k=1
)[0]
```

Pass `status_weights` in payload to generated script.

## Common Patterns by Seeder Type

### Master Seeder (Idempotent)

```python
class MyMasterSeeder(BaseMasterSeeder):
    priority = 10
    
    def run(self):
        for item in self.get_data():
            if not frappe.db.exists("DocType", {"field": item.value}):
                frappe.get_doc({...}).insert()
```

### Transaction Seeder (Non-idempotent, uses randomness)

```python
class MyTransactionSeeder(BaseTransactionSeeder):
    priority = 200
    
    def run(self):
        payload = {
            "status_weights": {"Draft": 1, "Submitted": 1, "Cancelled": 1},
            "count": self.get_volume("my_docs"),
            "source_docs": self.ctx.cache_get("source_cache_key"),
        }
        script = self.build_script(payload)
        self._exec(script)
```

## Debugging Checklist

When a seeder fails:

1. **Check ERPNext logs**: `docker logs demostackkit-backend-1`
2. **Validate industry**: `demostackkit validate <slug>`
3. **Run single phase**: `demostackkit seed <slug> --phase transactions`
4. **Common errors**:
   - `ValueError: Invalid format specifier` → Dict in f-string, use `json.dumps()`
   - `NameError: '_WEIGHTS' not defined` → Host global in script, pass via payload
   - `SeedValidationError: missing cache` → Key mismatch, check exact cache key name
   - `LinkValidationError` → Wrong reference (bank account, warehouse, etc.)
   - `ValueError: empty range in randint` → Guard clause needed for empty/small lists

## Testing Requirements

Per AGENTS.md:
- Run `make test-unit` before declaring complete
- Add test in `tests/unit/` that exercises actual behavior
- See `tests/unit/test_sales_invoices.py` for pattern: execute generated script against faked ERPNext
- Run `make lint` before PR

## Adding a New Industry

```bash
make new-industry SLUG=furniture
# Edit industries/furniture/industry.yaml
# Add seeders in industries/furniture/seeders/
demostackkit validate furniture
demostackkit up furniture
```

## Shared Seeders (demostackkit/seeders/)

Run for ALL industries meeting module/volume gates:
- Opening Stock, Purchase Receipts, Purchase Invoices
- Production (Work Orders, Job Cards)
- Delivery Notes, Sales Invoices
- Returns (RTV, Customer Returns)
- Payroll, Projects, Maintenance, Assets
- Batch/Serial tracking, Subcontracting