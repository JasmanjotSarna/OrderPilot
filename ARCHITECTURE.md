# OrderPilot AI architecture

The static UI talks to FastAPI. A separate Python worker consumes persistent SQL jobs when optional AI is enabled. Local rules require no worker or cloud account.

## Deployment boundaries

| Component | Local | Staging and production |
| --- | --- | --- |
| frontend/ | Next.js static export served on loopback | One Cloudflare Pages project per environment serving out/ |
| backend/ | FastAPI on loopback | Render web service running one Uvicorn process |
| Persistence | SQLAlchemy SQLite under backend/data | PostgreSQL via psycopg 3 |
| Identity | Fixed local operator and business 1 | Supabase Auth and database memberships |
| Images | Private data/private directory | Private Supabase Storage bucket |
| Suggestions | Rules only by default | Same default, optional Gemini or Ollama |

Only NEXT_PUBLIC_API_URL enters the frontend build. No server actions, Next API routes or runtime Node server. FastAPI owns parsing, authorisation, storage, exports and provider calls. Hosted settings fail closed if required adapters or host configuration are missing. Each environment needs independent credentials, databases and buckets.

## Trust and tenancy

A local installation is one trusted business on a private computer. Never share it over a network. Hosted sign-in passes credentials over HTTPS to /session, which exchanges them for a Supabase access token. The browser keeps it in memory. Reloading clears it. FastAPI verifies the bearer with Supabase /auth/v1/user on every protected request, rejects anonymous users and checks the subject against X-Business-ID in memberships. A submitted business ID alone grants nothing. The CLI provisions memberships outside the public API.

| Capability | Viewer | Operator | Owner |
| --- | --- | --- | --- |
| Read orders, catalogue and unexpired files | Yes | Yes | Yes |
| Enter orders, edit pending lines, attach images and request suggestions | No | Yes | Yes |
| Export approved orders | No | Yes | Yes |
| Manage products, approve, reject or delete images | No | No | Yes |
| Inspect audit and AI usage | No | No | Yes |

Each business-owned query uses scoped() or record(). Writes derive business_id from the verified membership. Composite foreign keys bind orders to customers and exports and images to orders. JSON product references are checked within scope before review. Catalogue SKUs and aliases stay business-specific. Application-level isolation requires exclusive backend database access. Do not expose application tables through Supabase Data API or grant browser database access. PostgreSQL additionally forces row-level security for business data. The transaction sets pilot.tenant locally before accessing protected tables. Policies cover both visibility and writes. Runtime roles must lack superuser and BYPASSRLS. SQLite uses server-side authorization only. Global scheduling tables contain routing IDs, lease timestamps and capacity reservations without customer content.

SQLite serializes writes with BEGIN IMMEDIATE. PostgreSQL locks the business row on writes to serialize reviews and spend reservations. Each process has a bounded pool and the API limits concurrent handlers. Catalogue browsing uses 50-row pages. Product lookup uses indexed normalized SKU, name and alias terms before a bounded fuzzy shortlist. The /state endpoint still includes full order history. Large histories and substring searches require further profiling.

## Order lifecycle and AI

Exact SKU, exact name and approved aliases precede fuzzy suggestions. Uncertain products stay unresolved. Only owners can finalize orders. Approved snapshots preserve catalogue details for Excel. Tally import remains unverified.

AI_PROVIDER defaults to off. An administrator must also enable the business. Each UI request requires confirmation and sends only one description and up to eight product names. The response can nominate an existing candidate only. No automatic approval, unit conversion or price inference. AI calls reserve the configured micro-USD amount before sending. Failures consume quota. UTC request and spend ceilings apply per business. Tokens are recorded when returned. Reservations are operator estimates, not provider invoices. A provider-side cap is needed for a hard billing guarantee.

## File lifecycle and audit

Reference attachments support JPEG, PNG, plain PDF and values-only XLSX up to 5 MiB. The PDF parser rejects encryption, forms, actions and annotations. Spreadsheet validation bounds the archive and rejects formulas, non-XML entries and external links. These checks do not provide malware scanning. Accepted documents retain their bytes and are delivered as downloads. The API bounds the byte stream, validates the decoded format, rejects animated or oversized images, re-encodes without original metadata and generates random keys under business prefixes. No attachment triggers OCR or model inference. Downloads require authorization. Hosted uploads use a signed PUT to a random private staging path. The backend validates the object and writes the accepted copy before making it available. The application rejects completion after fifteen minutes. The provider signature may live longer. The retention sweep cleans up old staging objects. Expired files become unavailable immediately. Run the purge command daily to remove expired objects and metadata. Deletion removes active copies and retains an audit identifier. Physical disk erasure and provider backup expiry cannot be guaranteed by this API. Storage and SQL have separate transactions. Reconcile orphaned objects after interrupted writes.

Audit events contain actor, action, business, target and timestamp. They exclude order bodies, credentials, prompts and images. Orders, historical snapshots, audit and usage records have separate lifetimes from file retention and currently persist. See [deployment procedures](DEPLOYMENT.md) and [schema](DATABASE.md).

## Scheduling and concurrency

Text orders use local parsing immediately. Only explicit AI suggestions enter the durable SQL queue. The browser POSTs to /ai/suggest with Idempotency-Key and polls /jobs/{id} while the user continues editing. The workflow moves from Queued to Processing and then Review Required for a candidate, Completed for no candidate or Failed when no retry is available. Review Required is the terminal handoff to a person. Order approval remains separate.

Dispatch picks the least recently served business with a due job, then the oldest due job in that business. A short PostgreSQL advisory lock coordinates claims and completions across workers. SQLite uses a write transaction. Neither holds a database connection during inference. Worker leases expire after 120 seconds and a late result cannot overwrite a newer lease. A crash after a provider accepts a request may incur another call. Idempotency guarantees one durable job per tenant and key, not exactly-once remote billing. Every subsequent attempt reserves additional budget.

Full database migrations use Alembic. SQLAlchemy pools belong to individual processes. Limit total API and worker connection budgets to the database allowance. Keep the global scheduler tables free of order data. See [local measurements](SCALABILITY_REPORT.md) for the observed limits and untested workloads.

## Phase 4 read and review paths

The static UI reads /dashboard, /orders and /orders/{id}. The dashboard aggregates status, trend by India calendar day, recent orders, pending unmatched lines and active or failed jobs. The history endpoint projects list fields with counts, customer search, reference search, status and deterministic date sorting. Orders and products default to 25 rows with a public page limit of 100. Explicit product ID hydration is bounded to 400. /state remains for compatibility and tests. Never use it to populate a large dashboard.

All application responses use no-store. A page retains only its active UI state. Effects ignore stale results and invalidate selections on navigation and changes. There is no cross-request shared catalogue cache. Writes retain the business lock for quota consistency. Product edits in the UI carry a version. Order revisions protect edits and owner approval checks product snapshots, required fields, active status and conflicting ratings. Older API clients that omit the optional version or expected snapshot have weaker stale-write protection.

Exact lookup uses tenant terms, with normalized name and alias variants. The shortlist for approximate matching is capped at 64 rows. Similarity is a string score. BUSINESS_MATCH_RULES can supply a JSON object keyed by business ID, e.g. `{"1":{"similarity":70,"margin":8}}`. Missing quantities and units remain empty. Approved aliases apply to the entire business. Operator-assisted corrections do not train a model. Worker suggestions stay subject to review.

Owner import preview and confirmation use the same bounded document and mapping. Validation rechecks the tenant's catalogue before applying the preview digest. A transaction covers the valid selected rows, term changes, audit event and import receipt. The browser submits catalogue content to FastAPI. The existing separate private direct upload adapter is for order attachments. Large imports can delay other writes in the same business. See [import guide](CATALOGUE_IMPORT_GUIDE.md) and [performance notes](PERFORMANCE_OPTIMIZATION.md).

