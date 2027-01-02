---
name: seeder-patterns
description: Critical seeder implementation patterns learned from fixes — script generation, deterministic randomness, cache handoff, state distribution, f-string escaping, status weights via payload, cache output markers.
---

# Key Implementation Patterns (CRITICAL - Learned from Fixes)

1. **Script generation, not API calls**: Each seeder builds a Python script string with JSON-embedded input data, runs it via `docker exec` inside the ERPNext backend container (`BaseSeeder._exec`). Uses real `frappe`/`erpnext` modules directly.

2. **Deterministic randomness**: Every seeder uses `self.ctx.random` (seeded `random.Random` from `industry.yaml`'s `seed.random_seed`), never Python's global `random` module.

3. **Cross-seeder handoff**: `SeedContext.cache_set()` / `cache_get()` passes data between seeders in the same run.

4. **State distribution**: Transactional documents use equal distribution across all valid ERPNext statuses for each DocType (not 30/30/40). Implemented via `rng.choices(list(status_weights.keys()), weights=list(status_weights.values()), k=1)[0]`.

5. **f-string escaping in generated scripts**: Use `{{` and `}}` for literal braces. Dictionary literals with quotes/colons inside f-strings cause `ValueError: Invalid format specifier` — pass via `json.dumps()` payload or extract to variables.

6. **Status weights via payload**: Never reference host-side global variables (e.g., `_POS_INVOICE_STATUS_WEIGHTS`, `_TASK_STATUS_WEIGHTS`, `_TIMESHEET_STATUS_WEIGHTS`) inside generated scripts. Pass `status_weights` through JSON payload.

7. **Cache output markers**: Use stdout markers like `DSK_PURCHASE_INVOICES::` to export data for downstream seeders.