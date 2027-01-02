---
name: testing-requirements
description: Mandatory testing requirements for DemoStackKit — run make test-unit before any change, add tests for seeder changes, run make lint before PR.
---

# Testing Requirements (MANDATORY)

Per AGENTS.md: **Always run `make test-unit` before declaring any change complete.** 
- If you add/change seeder logic, add/update a test in `tests/unit/` that exercises actual behavior (see `tests/unit/test_sales_invoices.py` for example of executing generated scripts against faked ERPNext stand-ins).
- Run `make lint` before PR.