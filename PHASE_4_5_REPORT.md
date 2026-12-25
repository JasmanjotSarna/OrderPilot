# OrderPilot AI — Phase 4.5 Engineering Report

**Date:** 25 December 2026  
**Status:** Implemented and verified locally  

## 1. Large Catalogue Search Optimization (Phase 4.5 A)
- **Root Cause Fixed:** `GET /products?q=` previously ran `cast(Product.aliases, SqlString).icontains(q)` across all tenant rows, forcing a full scan (1,894 ms P95 at 50,000 products).
- **Changes:**
  - Replaced JSON-to-string cast with a tenant-scoped `product_terms` (`Term`) subquery (`Product.id.in_(scoped(db, Term)...)`).
  - Added Alembic migration [v5_phase45.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/migrations/versions/v5_phase45.py) creating PostgreSQL `pg_trgm` GIN indexes on `products.(name, sku, brand, barcode)` and `product_terms.term`, plus composite `(business_id, brand)` index on both SQLite and PostgreSQL.
  - Skipped redundant `DISTINCT brand` queries on paginated `offset > 0` requests.
  - Added `AbortController` request cancellation and 200ms debouncing to `/products` and `/orders` search effects in [page.tsx](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/frontend/app/page.tsx).

## 2. High-Concurrency Reliability (Phase 4.5 B)
- **Changes:**
  - Bypassed `app.state.admission` semaphore for `/health` probes.
  - Added bounded `ADMISSION_TIMEOUT` (default `5`s) on `app.state.admission.acquire()`, returning `503 Service Unavailable` with `Retry-After: 1` when saturated instead of hanging connections.
  - Increased Uvicorn `backlog=4096` and `timeout_keep_alive=15` in [server.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/load/server.py).

## 3. Database Integrity & Backup/Restore Verification (Phase 4.5 C)
- **Changes:**
  - Added `STRICT_VERSION=1` (and hosted mode) enforcement in `save_product()` requiring `version` on product updates (`422` if omitted, `409` on mismatch).
  - Added `restore-check` command in [manage.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/manage.py) verifying SQLite online backup restoration into `:memory:` with `PRAGMA integrity_check` and `PRAGMA foreign_key_check`.
  - **Drill Result:** `RESTORE_OK {'businesses': 1, 'products': 50, 'orders': 20, 'customers': 10}`.

## 4. Customer-Specific Product Aliases (Phase 4.5 D)
- **Schema:** Added `customer_aliases` table in [v5_phase45.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/migrations/versions/v5_phase45.py) with `(business_id, customer_id)` composite FK, `(business_id, customer_id, norm_alias, active)` index, and PostgreSQL Forced Row-Level Security (`pilot.tenant`).
- **API & Matching:**
  - `GET /customers`, `GET /customers/{customer_id}/aliases`, `POST /products/{key}/customer-aliases` (owner-only, `confirmed: true`, conflict-checked, preserves superseded alias history with `active=False`).
  - Updated `electrical.explain()` hierarchy: `sku` -> `barcode` -> `customer_alias` -> `aliases` (business) -> `name` -> `fuzzy`.
  - Tested in [test_phase4_5.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/test_phase4_5.py) on both SQLite and PostgreSQL 17.12 (0 cross-customer or cross-business leaks).

## 5. Independent Matching Challenge Evaluation (Phase 4.5 E)
- Created [evaluate_challenge.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/evaluate_challenge.py) with **320 independently authored fictional orders** (360 lines) covering Hinglish, spelling mistakes, missing quantities, conflicting specs, customer-specific aliases, unknown items, and exact SKUs.
- **Measured Results:**
  - Line extraction recall: `360/360` (100%)
  - Supported Top-1 / Top-3 candidate recall: `270/280` (96.4%)
  - Explicit unit accuracy: `280/280` (100%)
  - Explicit quantity accuracy: `270/280` (96.4%)
  - Customer-specific alias accuracy: `40/40` (100%)
  - Invented quantities: `0`
  - Confident conflict links: `0/40`
  - Unknown confident links: `0/40`
  - Cross-tenant leaks: `0`
