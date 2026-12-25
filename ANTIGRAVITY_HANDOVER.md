# Antigravity Engineering Handover

**Handover Date:** 25 December 2026  
**Previous Agent:** OpenAI Codex  
**Taking Over:** Antigravity  

## 1. Where Codex Actually Stopped

Codex completed **Phase 4 (Performance & Catalogue Intelligence)** on **23 December 2026**, documented in [PHASE_4_REPORT.md](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/PHASE_4_REPORT.md) and [TASKS.md](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/TASKS.md).  
No Phase 4.5 or Phase 5 files (`PHASE_4_5_REPORT.md`, `PHASE_5_PLAN.md`, `PHASE_5_REPORT.md`, `AI_ARCHITECTURE.md`, etc.) exist in the repository yet.

## 2. Current Repository Architecture

- **Frontend (`frontend/`):** Next.js 16 static export (`output: 'export'`), TypeScript, Tailwind CSS. Single-page workspace in [page.tsx](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/frontend/app/page.tsx) (1,792 lines) plus [importer.tsx](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/frontend/components/importer.tsx) (386 lines). Only `NEXT_PUBLIC_API_URL` is embedded in the static build.
- **Backend (`backend/`):** Python 3.14, FastAPI, SQLAlchemy 2.1, Pydantic 2.14, Alembic 1.20.
  - [main.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/main.py) (1,146 lines): models, auth/tenant middleware, products, orders, Excel export, attachments, AI suggestion enqueue, `/match`.
  - [queries.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/queries.py) (188 lines): `/dashboard`, `/orders` paginated history, `/orders/{id}`.
  - [catalogue.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/catalogue.py) (506 lines): CSV/XLSX import template, preview, validation, confirmation, and import history.
  - [electrical.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/electrical.py) (304 lines): deterministic Hinglish/electrical attribute normalization, conflict detection, `explain()`, `split()`.
  - [adapters.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/adapters.py) (274 lines): `LocalStore`, `SupabaseStore`, upload sanitization, `suggest()` for Gemini/Ollama.
  - [worker.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/worker.py) (236 lines): persistent SQL job queue, round-robin tenant dispatch, RPM/TPM/budget caps, retries.
  - [schema_v2.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/schema_v2.py) (82 lines): `Job`, `Term`, `Receipt`, `Lane`, `Dispatch`, `Capacity`.
  - [manage.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/manage.py) (155 lines): CLI for provisioning, attachment purge, reindexing.
- **Database:** SQLite (`backend/data/orders.db`, `backend/data/demo.db`) and PostgreSQL 17.12 (via `@embedded-postgres` in `.tools/`) with Forced Row-Level Security (`pilot.tenant`). Migrations: `eeb3a0df6c9c_initial.py` -> `v2_queue.py` -> `v4_catalogue.py`.
- **Load & Evaluation:** `load/` (k6 scripts, `server.py`, `run.py`, `scale.py`, `reconcile.py`, `phase4-results.json`), `backend/evaluate.py`, `backend/smoke.py`, `backend/browser_flow.py`, `backend/phase4_browser.py`.

## 3. Existing Working Functionality & Baseline Test Status (25 Dec 2026)

- **SQLite pytest suite:** `24 passed` (`17.26s`).
- **Ruff (`api/`):** `All checks passed!`
- **Mypy (`api/`):** `0 errors`.
- **ESLint (`app`, `components`) & TypeScript (`tsc --noEmit`):** Passed (`exit 0`).
- **PostgreSQL integration tests (`test_tenants.py`):** Not yet re-run in this session (requires starting `.tools` embedded PostgreSQL or local PostgreSQL).

## 4. Uncommitted Changes & Git State

- `Order Pilot AI/` is an untracked directory inside a parent Git work tree (`C:\Users\jasma`). No project-level `.git` repository exists inside `Order Pilot AI/`. All existing files from Codex's 23 Dec 2026 session are intact on disk.

## 5. Missing Dependencies & Technical Debt Identified

1. **Large Catalogue Search (`GET /products?q=...`):** Uses `icontains` across 5 columns including `cast(Product.aliases, SqlString)`, causing full-tenant scans (1,894 ms P95 at 50,000 products). Needs PostgreSQL `pg_trgm` GIN / indexed term search + frontend debouncing & `AbortController`.
2. **High-Concurrency Reliability:** `app.state.admission` semaphore (`min(24, DB_POOL_SIZE)`) wraps all requests including `/health`; Uvicorn runs with default backlog/concurrency; 250–500 VU bursts experienced TCP refusals.
3. **Stale-Write Protection:** `save_product()` only checks `item.version` if `item.version is not None`. Needs strict version enforcement (or explicit legacy opt-out) and backup/restore drill verification.
4. **Customer-Specific Aliases:** Only business-wide `Product.aliases` exist. No `customer_aliases` table or customer-scoped matching/confirmation exists yet.
5. **Independent Matching Evaluation:** `evaluate.py` uses template-generated data (240 messages). Needs a >=300-order independently authored challenge dataset.
6. **Phase 5 AI & Document Extraction:** Attachments are reference-only. No OCR engine (`rapidocr-onnxruntime` / `pytesseract` / `pypdfium2` or `pdf2image` not installed yet), no image preprocessing, no structured order/line extraction pipeline, no multi-stage document extraction jobs, no zero-spend global switch, and no split-screen document/OCR review UI.

## 6. Recommended Continuation Sequence

1. **Phase 4.5 (Hardening & Customer Aliases):**
   - Optimize large catalogue search (`pg_trgm` on PostgreSQL + term/prefix query optimization + frontend debounce/`AbortController`).
   - Tune Uvicorn/admission/pool handling and add graceful 503 overload responses.
   - Tighten stale-write protection on product/order updates and verify SQLite/PostgreSQL backup & restore.
   - Implement `customer_aliases` (DB migration, RLS, API, UI confirmation, matching priority, cross-customer/business isolation tests).
   - Build & run >=300-order independent challenge evaluation dataset.
2. **Phase 5 (Advanced AI Order Extraction & Split-Screen Review):**
   - Install/verify lightweight local CPU OCR (`rapidocr-onnxruntime`, `pypdfium2` / `opencv-python-headless` if compatible with Python 3.14, or `Pillow` + `pypdf` + `openpyxl` + `rapidocr-onnxruntime`).
   - Build input classifier, deterministic parsers (XLSX, CSV, digital PDF), image preprocessor (EXIF/rotation, contrast, blur/resolution check, bounded PDF rendering), and OCR/vision adapter pipeline with global zero-spend switch & provider health.
   - Upgrade Hinglish parser for corrections, cancellations, shared quantities, Hindi numerals, and historical reference flagging.
   - Build multi-stage background extraction jobs (`Uploaded` -> `Validating` -> `Preprocessing` -> `Reading document` -> `Extracting order lines` -> `Matching products` -> `Validating results` -> `Needs review` / `Completed` / `Failed`).
   - Upgrade Order Review into a split-screen workspace with image/PDF/OCR viewer (zoom, rotate, page nav) alongside inline-editable order lines, keyboard navigation, customer-alias confirmation, and review summary.
   - Build Phase 5 multi-format evaluation suite and run full verification (SQLite, PostgreSQL, Ruff, Mypy, ESLint, TSC, Next build, Playwright full journey, and load checks).
