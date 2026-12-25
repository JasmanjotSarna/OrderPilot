# OrderPilot AI • Phase 4 engineering handoff • 23 December 2026

## 1. Executive summary

The local workflow is implemented and verified through Excel export. Phase 4 remains open. Large synchronized bursts had connection refusals, the mixed burst missed the catalogue latency gate and automatic linking was below 95% when suggestions are excluded. No deployment, paid infrastructure, real customer data or live AI calls were used.

## 2. Files created and modified

- Backend additions include api/catalogue.py, api/electrical.py, api/queries.py, api/test_phase4.py, migrations/versions/v4_catalogue.py, evaluate.py and phase4_browser.py.
- Updated backend/api/main.py, manage.py and worker.py, backend/smoke.py and backend/.env.example. Updated frontend/app/page.tsx and added frontend/components/importer.tsx.
- Updated load/server.py, burst.js and README.md. Added profile_local.py, run.py, workflows.js, reconcile.py, scale.py, requirements.txt and phase4-results.json under load. Updated .github/workflows/checks.yml and .gitignore.
- Added the Phase 4 plan, this report, import guide, accuracy report, performance investigation and screenshots in evidence. Updated README, AGENTS, TASKS, ARCHITECTURE, DATABASE, PROJECT_PLAN and SCALABILITY_REPORT. The source snapshot is local and ignored. The project was untracked inside a parent Git work tree. No commit or push was made.

## 3. Existing problems and errors encountered

The dashboard over-fetched full records. Catalogue forms could lose concurrent changes. Review validation looked up products individually. Aliases could conflict. Similar descriptions could conceal a different electrical specification. The smoke test assumed a single page. Development also exposed an ambiguous shared alias, a worksheet identity mismatch on confirmation, stale product selection after alias edits, an unreliable browser selector, a pagination text assertion and lint/type errors. Regression checks were added or corrected. The benchmark exposed unresolved high-load errors.

## 4. Root causes established

Full-state synchronization and per-line queries were evident from source. The old queries included a tenant scan and sort. Writes serialize by business. The browser's first worksheet was represented differently across calls. Explicitly canonicalizing it fixed the receipt mismatch. Shared aliases now stay ambiguous. Failed connections occur at the transport layer. The exact reason the listener refused connections is still unresolved.

## 5. Performance improvements and regressions

The UI fetches relevant summaries and bounded pages. Exact lookup and validation batch work. Single and ten-user composite P95 improved in the measured runs, while 50- and 100-user composite P95 worsened. [Performance investigation](PERFORMANCE_OPTIMIZATION.md) describes contention, measurement limits and next experiments.

## 6. Database improvements

Alembic v4 adds per-business barcode uniqueness, product versions, structured optional fields, order timeline and product paging indexes, and protected import history. Existing raw terms remain usable. A scoped maintenance command rebuilds normalized terms. A labelled demo SQLite backup passed integrity checking before reindexing. Restoring that backup was not tested in this phase.

## 7. Catalogue import

An owner can download a template, preview CSV or XLSX, choose a sheet, map fields, resolve duplicates, inspect changes, validate and confirm. Valid changes commit atomically. Invalid rows are excluded and available in correction reports. The digest binds input and decisions to a business. Replays reuse a receipt. See [catalogue guide](CATALOGUE_IMPORT_GUIDE.md).

## 8. Matching intelligence

The order parser handles Hinglish separators, common units, decimal amounts and electrical attributes. SKU, barcode, normalized name and approved alias take priority over suggested candidates. Colour, current, area, pole and related conflicts prevent confident mismatches on tested cases. No missing quantity or unit is filled from a catalogue. Similarity scores do not establish safety. Brand vocabulary, shortlist size and free-text coverage remain limited.

## 9. UI changes

Review keeps the customer message beside editable rows, with alternative candidates, missing or conflicting attributes, quantity correction, catalogue search, alias approval, draft saving, keyboard navigation and unmatched filtering. Pricing is shown only where the required figures and compatible units are present. The demo and user role labels avoid guessing hosted database configuration.

## 10. Security

Business scope, role checks, PostgreSQL forced RLS, immutable approved snapshots and private files remain in place. Tests cover foreign IDs, history, aliases, imports, stale edits, replay and invalid approvals. Purchase price is excluded from product snapshots. No shared application cache was introduced. Legacy clients can omit version or expected snapshot fields. Restrict those clients before a hosted launch. Real hosted credentials, object policies and provider billing controls remain unverified.

## 11. Before and after

The following table reports P95 in milliseconds for completed samples. A composite journey submits text, obtains an upload ticket, sends a mock object, finalizes the upload and enqueues a mock suggestion. Completion excludes worker inference. Failures are retained.

| VUs | Before orders | After orders | Before composite | After composite | Completed before → after | Refusals after |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 141 | 120 | 346 | 324 | 1 → 1 | 0 |
| 10 | 730 | 691 | 1719 | 1380 | 10 → 10 | 0 |
| 25 | 545 | 572 | 2396 | 2315 | 25 → 25 | 0 |
| 50 | 566 | 1083 | 3587 | 4838 | 50 → 50 | 0 |
| 100 | 2586 | 2218 | 9219 | 11544 | 100 → 100 | 0 |
| 250 | 6178 | 11620 | 22351 | 36428 | 250 → 238 | 12 |
| 500 | 14974 | 8171 | 49136 | 36188 | 500 → 345 | 155 |
| 500 with retries | 16257 | 15973 | 49771 | 59818 | 500 → 500 | 484 |

## 12. Accuracy

Two synthetic businesses, 600 products each, 240 messages and 720 lines. Each split ranked 300/300 supported products first and linked 280/300 automatically. All 316 explicit amounts and units per split were recovered. No invented quantities, foreign candidates or confident conflict links were observed. Repeated templates constrain generalization. See [accuracy breakdown](MATCHING_ACCURACY_REPORT.md).

## 13. Automated verification

24 SQLite tests and 19 PostgreSQL tests passed. The suites overlap. Ruff passed. Mypy found no errors across 17 source files with the project's ignore-missing-imports setting. Untyped function bodies have limited checking. ESLint, TypeScript and Next.js static production build passed. The CI workflow now includes PostgreSQL Phase 4 tests. GitHub-hosted execution was not exercised.

## 14. Browser evidence

Edge via Playwright used an isolated business and an in-memory API. It downloaded the template, selected one duplicate, imported 500 products, found EL-499, extracted a two-line Hinglish order, selected the second product and corrected the first quantity from 3 to 4. It approved an alias, approved and exported the order, checked alias reuse in a second order, reloaded and reopened the first order. A second business could not see its order, catalogue or imports. Reload persistence was checked in-process. The additional live demo test checked an approved workbook, pagination and mobile width.

[Import preview](evidence/import.png) · [Desktop review](evidence/review.png) · [Mobile review](evidence/mobile.png)


## 15. Measured concurrency

Fifty simultaneous clients succeeded on each dedicated endpoint probe. P95 was 1,648 ms for text, 1,009 ms for dashboard and 938 ms for search. In the mixed one-iteration burst, search P95 was 1,043 ms, over the 1,000 ms limit. The combined 100-user submission journey completed 100/100 but its text P95 was 2,218 ms. This evidence does not establish a guaranteed concurrency level. A 500-user burst is outside the demonstrated reliable range.

See [full scalability table](SCALABILITY_REPORT.md) for the distribution of latencies, throughput, failures, database costs, resource use and queue times. Tests use local PostgreSQL, a mock worker and synthetic upload objects. The field workload, sustained concurrent uploads, hosted identity and large customer documents may differ substantially.

The 15-minute test completed 3,016 workflows and 4,897 HTTP requests with zero observed failures or refusals. It saved 1,131 orders. All 380 mock jobs reached review. P95 queue wait was 248.46 ms and worker processing was 105.13 ms. The run lasted 915.7 seconds including graceful completion, averaging 5.35 HTTP requests per second. With 12–18 seconds of think time per task, P95 was 92 ms for text, 93.25 ms for dashboard and 80 ms for search. This paced case met the 99.5% initial success gate.

The added scale fixture initially hit an ambiguous PostgreSQL generate_series signature. Explicit integer casts fixed it. With 1,000 registered businesses, including 900 idle, each 50-VU missing-product probe completed 50/50. Search P95 rose from 489 ms at 100 products to 504 ms at 1,000, 647 ms at 10,000 and 1,894 ms at 50,000. Text submission P95 was 1,142 ms for shared-business traffic and 989 ms for uneven traffic. The 50,000-product search missed the target.

Across all 33 runs, 4,155 acknowledged order creations matched 4,155 receipts and distinct order targets. No missing targets or repeated receipt keys were observed, including the retry run. This checks accepted writes in the benchmark database. It cannot detect an unrelated orphan with no receipt or guarantee survival of a machine failure.

## 16. Remaining limitations

**Partially implemented.** The matching dataset reuses templates. There is no customer-specific alias namespace. The 64-product fuzzy shortlist can miss plausible variants. Unresolved lines can trigger individual searches. Large substring searches and long same-business writes need more work. Some legacy API protections are optional for compatibility. Transaction profiling excludes commit time. Reconciliation checks known receipts against orders and acknowledgements, without proving crash durability. The 15-minute test used paced traffic while local builds and checks were active.

**Not implemented.** No automatic learning from unapproved corrections, automatic order approval, public launch, payment integration, direct WhatsApp integration or advanced multimodal extraction. The latter features remain outside Phase 4. No independent kernel-level attribution of TCP refusals.

## 17. Unverified integrations

**Implemented but unverified in hosted conditions.** Supabase Auth, private Storage, Render, Cloudflare Pages, AI providers, container builds and GitHub-hosted CI. Tally compatibility and disaster recovery have not been demonstrated. No live provider charges were incurred.

## 18. Production readiness

**Implemented and verified locally.** Catalogue, review, business authorization checks, versioned edits, durable synthetic job processing and workbook export. **Blocked for a production capacity claim.** Repeat the measurements on a fixed release build with representative traffic, independent load generation, hosted integration evidence and recovery drills. Keep development on fictional data.

## 19. Recommended Phase 5

Prioritize repeatable latency tests with isolated load generation, socket tracing under burst traffic, indexed search for large catalogues, tighter stale-edit contracts, independent language evaluation and storage/restore verification. Preserve review gates. Establish explicit authorization and a spending limit before any real AI or hosted experiment.

## 20. Windows startup and URLs

These commands assume dependencies are installed, the demo is seeded and frontend/out has been built. Stop existing listeners before starting a second copy. All servers bind to loopback. Start each block in its own PowerShell window.

```powershell
Set-Location 'C:\Users\jasma\Downloads\Order Pilot AI\backend'
$env:ORDERPILOT_DEMO='1'
..\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

```powershell
Set-Location 'C:\Users\jasma\Downloads\Order Pilot AI\frontend'
..\.venv\Scripts\python.exe -m http.server 3000 --bind 127.0.0.1 --directory out
```

Open [the application](http://127.0.0.1:3000) or [health check](http://127.0.0.1:8000/health). The local parser works with AI off. For configured AI run the worker from backend with the same environment using `..\.venv\Scripts\python.exe -m api.worker`. See [Windows verification](README.md), [operations](DEPLOYMENT.md) and [load commands](load/README.md).
