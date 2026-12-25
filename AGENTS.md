# Conventions
Keep development local. No public deployment, paid resources or real customer uploads. Keep secrets in backend environment variables. Only NEXT_PUBLIC_API_URL belongs in the static UI. Exclude local data, backups and credentials from source control and build contexts.

Run API commands in backend/ and frontend checks in frontend/. Use Alembic migrations and test with disposable databases. Use scoped() and record() for every tenant-owned query and derive business_id from verified membership. Add negative authorization tests for new endpoints and storage operations. Never infer absent quantities or silently copy catalogue units into customer input. Keep human approval, immutable approved snapshots and labelled demo records. Update TASKS.md at handoff.

Use disposable benchmark databases named bench on loopback only. Keep raw load logs private. Re-run the two tenant suites, evaluation and browser workflow when changing imports, aliases or approvals. Do not lower performance or accuracy gates. Keep the Phase 3 measurements separate from Phase 4.

