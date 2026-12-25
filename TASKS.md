# Engineering handoff

## Completed locally

- [x] Move UI and API to frontend/ and backend/. Keep the static UI independent of Next server features.
- [x] SQLAlchemy models, Alembic baseline, SQLite and psycopg configuration. Import the original demo into backend/data/demo.db without changing the source. Preserve the 20 orders, 50 products and 10 customers.
- [x] Local and Supabase identity adapters, business membership provisioning, role enforcement, scoped orders, catalogue, customers, files, exports, audit and usage.
- [x] Local and Supabase private object adapters. Validate and re-encode images, block expired downloads, implement owner deletion and scheduled purge command.
- [x] Opt-in Ollama and Gemini suggestions, consent checks, per-business UTC limits, token tracking and reserved cost budgets. Rules remain available without any provider.
- [x] Add Dockerfiles, optional loopback Compose, GitHub Actions checks and environment-specific runbook. No deployment jobs.
- [x] Verify 16 SQLite tests and 11 PostgreSQL tenant tests, Ruff, mypy, ESLint, TypeScript, static export and Edge flows. Test SQLite online backup and in-memory restore with integrity and foreign-key checks. Compile metadata for PostgreSQL.

## Scalability work completed locally

- [x] Install v2_queue via Alembic. Add pooled connections, tenant indexes, product search pages, exact term lookup and PostgreSQL row-level security. Restrict runtime database roles and test policy enforcement directly.
- [x] Implement persisted AI jobs with fair dispatch, worker leases, bounded concurrency, request and token reservations, exponential retries, idempotency and asynchronous UI status polling.
- [x] Implement scoped signed uploads, private staging, image and document validation, retention cleanup and cross-tenant tests. PDF and XLSX are reference attachments only.
- [x] Run k6 against 100 synthetic tenants on local PostgreSQL 17.12. Record 10, 50, 100 and 500-user bursts plus a separate 500-user retry run. The no-retry stress run lost 58% of workflows. See [measured results](SCALABILITY_REPORT.md).
- [x] Verify the UI build, lint, types, migration of the demo and browser workflows. Stop the isolated PostgreSQL and mock benchmark processes.

## Pending verification and next work

- [ ] Profile admission, connection refusals, database locks and upload latency. Paginate order history and replace full /state refreshes. Add sustained workloads, realistic file sizes, a 1,000-business fixture and defined latency objectives before any capacity commitment.


- [ ] Run CI on an authorized repository. Repeat the local PostgreSQL migration and tenant tests in CI. Docker image builds still require Docker.
- [ ] Only with deployment authorization, test isolated staging with fictional accounts. Check Supabase Auth, private bucket policies, retention scheduling, Render health and Cloudflare Pages. External adapter tests currently use mocks. No external model was called.
- [ ] Verify billing caps and actual model behavior before enabling AI. Add owner membership management and structured-data retention policies before customer use.
- [ ] Implement catalogue imports, PDF extraction, image extraction, mapping profiles and Tally verification in future phases.

Follow [DEPLOYMENT.md](DEPLOYMENT.md). No public deployment, billable resources or real customer transfers are authorized.

## Phase 4
- [x] Audit, baseline source snapshot and acceptance plan.
- [ ] Profile and stabilize reads and writes.
- [ ] Import, matching, review, evaluation, load and browser checks.

- [x] Original instrumented bursts, SQL plans, dashboard aggregates, paginated history and product routes. UI migrated off /state. No pool size change.
- [x] Owner catalogue import preview, confirmation and history. Initial 19 SQLite and 14 PostgreSQL tests passed.

## Phase 4 verification in progress
- [x] v4 migration, bounded dashboard/history and review, import and electrical matching implemented.
- [x] Original and post-change load bursts recorded. Preserve high-concurrency failures.
- [x] SQLite and PostgreSQL tenant tests and Edge workflow through 500-item import, alias reuse, approval and export passed before final regression additions.
- [x] Finish 15-minute workload, scale probes, final tests and handoff.


## Phase 4 handoff • 23 December 2026
- [x] Completed the 15-minute test and the four search sizes through 50,000 products. Reconciled 4,155 receipts across 33 runs. Preserved measured failures in load/phase4-results.json.
- [x] SQLite 24 and PostgreSQL 19 passed. Ruff, Mypy, ESLint, TypeScript, static build, Edge isolated workflow and demo smoke passed. See PHASE_4_REPORT.md and SCALABILITY_REPORT.md.
- [ ] Verify hosted adapters and recovery only under appropriate authorization.

## Phase 4.5 & Phase 5 handoff • 25 December 2026
- [x] Phase 4.5: Added `pg_trgm` GIN indexes + `Term` search subquery (`v5_phase45`), `AbortController` frontend search cancellation, bounded `ADMISSION_TIMEOUT` `503` overload handling, `STRICT_VERSION=1` option, `manage.py restore-check` drill (`RESTORE_OK`), `customer_aliases` with RLS + history, and 320-order challenge evaluation (`evaluate_challenge.py`).
- [x] Phase 5: Built `api/extraction.py` (CSV, XLSX, digital PDF, scanned PDF via `pypdfium2`, image preprocessing + local CPU `RapidOCR`), `api/ai_providers.py` (strict schemas, `AI_ZERO_SPEND`, `/ai/health`), `POST /orders/extract`, advanced Hinglish/Devanagari parsing (`electrical.py`), split-screen zoom/rotate/customer-alias/undo review UX (`page.tsx`), and `evaluate_phase5.py`.
- [x] Verified 34 SQLite tests, 29 PostgreSQL 17.12 tests, Ruff, Mypy (29 files), ESLint, TypeScript, Next.js static build, and Playwright (`phase4_browser.py` + PDF visual renders in `evidence/pdfs/`).
- [x] Phase 5C/5D/5E: Added `v8_sales_workspace` migration, `api/finance.py` (`Decimal` engine, Indian words, owner-only margin), `api/pdf_studio.py` (4 Quotation + 5 Booklet PDF templates), `api/sales.py` (Business Profile, Price Lists, Quotations, Revisions, Conversion, Booklets), `test_sales_workspace.py`, and frontend `QuotationsView` / `BookletsView` / `BusinessProfileView`.
- [x] Commercial SaaS Transformation & Experience Upgrade: Fixed quotation partial-save data loss, enforced `Draft -> Finalized -> Sent -> Accepted -> Converted` transitions, preserved negotiated prices/terms on conversion, added doc-discount proportional margin calculation, wired server-side dashboard issue filters (`unmatched`, `missing_qty`, `conflicts`, `incomplete_pricing`) + actionable attention queue, replaced hardcoded onboarding checklist flags with persisted signals, crafted original OrderPilot SVG brand mark + geometric Pilot companion (`brand.tsx`, `icon.svg`), built 5-scene scroll-driven homepage (`scroll-story.tsx`), split-screen auth (`auth-split.tsx`), dual-mode Pilot AI (`POST /pilot/public` + multi-turn `POST /pilot/ask`), and verified SQLite (34 passed), PostgreSQL 17.12 Forced RLS (29 passed), Ruff, Mypy (27 files), Next.js static build (12 routes), and Playwright 6-viewport checks + scroll video (0 overflows).
- [ ] Next: Re-run 50k `load/scale.py` with `pg_trgm`, test TallyPrime Excel/XML in an isolated TallyPrime desktop test company, and begin Phase 9 controlled pilot under authorization.

