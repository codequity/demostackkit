---
name: food-processing-industry
description: Food Processing industry specifics — paths, CSV files, seeder locations, and industry.yaml config details for DemoStackKit.
---

# Food Processing Industry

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