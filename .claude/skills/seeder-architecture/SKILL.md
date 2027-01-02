---
name: seeder-architecture
description: DemoStackKit seeder architecture — base classes, shared vs industry seeders, loader discovery, master vs transaction seeder types, priority ordering.
---

# Seeder Architecture

### Seeder Types

| Type | Base Class | Idempotent | Priority | Use Case |
|------|------------|------------|----------|----------|
| Master | `BaseMasterSeeder` | Yes | 10 | Company, Items, Warehouses, BOMs |
| Transaction | `BaseTransactionSeeder` | No | 200 | Sales Orders, Purchase Receipts, Stock Entries |

### Base Classes

- `demostackkit/seeder/base.py` → `BaseMasterSeeder`, `BaseTransactionSeeder`

### Shared Seeders

- `demostackkit/seeders/` — Run for every industry that meets module/volume gates

### Industry Seeders

- `industries/<slug>/seeders/` — Industry-specific items, BOMs, quality parameters

### Loader

- `demostackkit/seeder/loader.py` — Auto-discovers and merges both shared and industry seeders

### Execution Flow

1. Master seeders run first (priority 10), idempotent
2. Transaction seeders run after (priority 200+), deterministic random
3. Cross-seeder data passed via `SeedContext.cache_set()` / `cache_get()`