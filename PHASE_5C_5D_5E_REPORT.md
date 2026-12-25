# OrderPilot AI — Phase 5C, 5D, 5E Engineering Report

**Date:** 25 December 2026  
**Status:** Implemented and verified locally  

## 1. Inherited Baseline & Changes Implemented
- Inherited Phase 1–6 + UX Transformation + Pilot Assistant (`32` SQLite tests, `27` PostgreSQL tests).
- **Database Migration ([v8_sales_workspace.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/migrations/versions/v8_sales_workspace.py)):** Added `business_profiles`, `document_sequences`, `price_lists`, `quotations`, and `catalogue_booklets` with PostgreSQL Forced Row-Level Security (`pilot.tenant`).
- **Financial Calculation Engine ([finance.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/finance.py)):** Pure `Decimal` (`ROUND_HALF_UP`) calculation of line/doc discounts, freight/packing/insurance, tax-inclusive/exclusive GST, Indian Rupees/Paise amount in words, and owner-only private margin/profit/markup calculator.
- **PDF Studio ([pdf_studio.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/pdf_studio.py)):**
  - 4 Quotation PDF templates: `executive`, `modern`, `compact_trade`, `showcase`.
  - 5 Product Booklet PDF templates: `editorial`, `wholesale`, `compact_price`, `visual_grid`, `promotional` (supporting price-free catalogues and customer price lists).
  - Visual inspection completed via `pypdfium2` renders in `evidence/pdfs/` (`quotation_executive_p1.png`, `quotation_modern_p1.png`, `booklet_editorial_p1.png`, `booklet_visual_grid_p1.png`).
- **Sales Workspace APIs ([sales.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/sales.py)):**
  - `GET/PUT /business-profile` (banking masked for non-owners; immutable snapshots on finalized quotations).
  - `GET/POST /price-lists`, `GET /price-lists/{id}/excel`.
  - `GET/POST /quotations`, `POST /quotations/from-enquiry` (reusing Hinglish `parse()`), `PUT /quotations/{id}`, `POST /quotations/{id}/status`, `POST /quotations/{id}/revise` (`-R1`), `POST /quotations/{id}/convert` (prevents duplicate conversion), `GET /quotations/{id}/margin` (owner-only), `POST /quotations/{id}/pdf`.
  - `GET/POST /booklets`, `POST /booklets/{id}/pdf`.
- **Frontend UI ([quotations.tsx](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/frontend/components/quotations.tsx), [booklets.tsx](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/frontend/components/booklets.tsx), [page.tsx](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/frontend/app/page.tsx)):** Added `Quotations`, `Booklet Studio`, and `Business Profile` in Settings, plus Pilot assistant shortcuts.

## 2. Verification Results
- **SQLite pytest (`pytest -q`):** `34 passed` in `42.43s`
- **PostgreSQL 17.12 integration (`test_tenants.py` .. `test_sales_workspace.py`):** `29 passed` in `41.56s`
- **Ruff & Mypy:** `All checks passed!` / `Success: no issues found in 29 source files`
- **Security:** Confirmed `403` for `operator`/`viewer` on `/quotations/{id}/margin` and `PUT /business-profile`, banking masking for non-owners, and `404` cross-tenant isolation across all new endpoints.

## 3. Remaining Limitations & Unverified Items
- Live TallyPrime desktop import, live Gemini/Ollama API calls, and live Supabase Auth/Storage remain unverified locally.
- Re-running the `50,000`-product `load/scale.py` k6 benchmark with `pg_trgm` remains pending.
