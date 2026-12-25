# OrderPilot AI project plan

## Goal

Help Indian electrical wholesalers turn informal orders into verified sales orders. Keep human approval, catalogue accuracy and a zero-account Windows workflow central. No public releases, paid resources or real customer uploads during development.

## Delivered foundation

1. Text intake, Hinglish parsing, deterministic matching, catalogue management, editable review, locked approval snapshots, history, dashboard metrics and approved Excel export.
2. Static Next.js frontend and FastAPI backend in a single repository. SQLite locally and a PostgreSQL configuration for hosting. Alembic revisions and a non-destructive Phase 1 importer.
3. Business memberships, three roles, scoped data access, audit trails and automated isolation checks. Separate local and Supabase adapters. Reference images, retention commands and opt-in candidate suggestions with business-level usage controls.
4. Local backup, Dockerfiles, optional Compose, CI configuration and environment runbooks.

## Next validation milestone

Run GitHub Actions on an authorized repository. Repeat the locally verified PostgreSQL migration and isolation tests in CI, then build both images and rehearse a clean volume restore. With separate authorization, use fictional staging users to check Supabase token expiry, revocation, private bucket policies, Render startup and Cloudflare origin configuration. Keep AI disabled until provider estimates and caps are reviewed.

## Product milestones

- Add XLSX catalogue and order import and PDF extraction beyond reference attachment validation and explicit-consent image extraction. Preserve original references and label extraction methods. Never silently fill missing specifications.
- Add business settings, owner-managed membership changes and export mapping profiles. Verify sample workbooks in an isolated Tally company before claiming compatibility.
- Before customer onboarding, address rate limits, sensitive log handling, retention for structured data, backup expiry, restoration rehearsals and pagination. Review concurrency measurements before adding infrastructure.

## Technical risks

Similar electrical specifications and package sizes require human verification. Stale edits require revision checks. Tenant leakage is a risk whenever new SQL or file paths bypass scoped helpers. Safety depends on server-only database credentials and private buckets. Provider costs can exceed estimates. SQL and object storage are separate systems and need reconciliation after interrupted writes. Migration and rollout checks are tracked in [TASKS.md](TASKS.md).


## Scaling targets and evidence

The engineering targets are 100 businesses, 50 active users, 100 concurrent submissions and 500 daily orders, with a future 1,000-business test tier. The SQL queue, pool bounds, PostgreSQL policies, signed upload path and indexed matching are implemented. The [local benchmark](SCALABILITY_REPORT.md) measures bursts only. Use the documented bottlenecks to prioritize staging work. Do not represent these targets as supported capacity.

## Phase 4 decision

Use [the engineering report](PHASE_4_REPORT.md) for current acceptance evidence. The local text order, catalogue import, owner approval and workbook workflow is the release candidate. Hold capacity and hosted launch decisions until repeatable mixed latency, retry behaviour, catalogue scale and representative matching are verified. Keep real customer information, paid services and public deployment out of development. Phase 5 proposals are subject to separate authorization.

