# Phase 4 implementation plan

The project is untracked under a parent Git work tree. A source snapshot is in .tools/before4.zip. Preserve the original demo and all customer data. Use only disposable fixtures and loopback services.

## Audit
The existing SQLite and PostgreSQL models, RLS, membership dependency, job leases, explicit approval and Excel snapshots stay. The worker releases its connection for inference. V2 already indexes terms and statuses. The UI duplicates catalogue filtering and reloads /state for unrelated writes. That endpoint selects every customer, export and order, including JSON lines and raw messages. Product validation performs one query per line. Writes lock the entire business even during external storage I/O. Aliases are unversioned and can collide. A stale catalogue form can overwrite changes. The fuzzy shortlist has no dimensional checks. The parser misses conjunctions and several units. The settings page assumes SQLite. The smoke test assumes all 50 products arrive together. The benchmark overrides storage and identity and its PG role must not bypass RLS. The parent repository has no project commit to roll back to.

## Sequence and gates
1. Profile original k6 journey, SQL plans, pool checkout, transaction time, process load and network failures. Keep the Phase 3 results. Avoid speculative pool tuning.
2. Add aggregate dashboard and bounded history/detail queries, deterministic sorting and 25-row pages (maximum 100), remove full client state refreshes. Batch review lookups.
3. Add reviewed migration for versioned catalogue fields and protected import history. Require owner confirmation, preview, bounded XLSX/CSV validation, conflict choices, idempotent atomic writes and reports.
4. Add electrical parsing, conflict checks, business aliases, alternatives and faster review. Keep missing quantities null and restrict approval.
5. Independently label development and held-out fixtures with at least 500 products, 200 messages and 500 lines. Target 95% supported identification, 98% explicit quantity and 95% explicit unit accuracy, zero confident hard conflicts, invented quantities or tenant leakage.
6. Run security, migration, regression and browser checks. Measure 1/10/25/50/100/250/500 bursts and a 15 minute sustained test. At 50 users target P95 under 2 s for orders and dashboard and under 1 s for search, initial success at least 99.5%, no retry duplicates or accepted order loss. Report failures, coverage and evidence separately.
7. Update runbooks, reports and handoff. No deployment, live AI or paid services.
