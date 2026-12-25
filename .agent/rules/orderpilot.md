---
trigger: always_on
---

# OrderPilot AI Workspace Rules

Before making architectural or schema changes, read `PROJECT_STATUS.md` and `AGENTS.md` in the repository root.

Key non-negotiable invariants:
1. Keep development local. No public deployment, paid resources, or real customer uploads.
2. Maintain both SQLite and PostgreSQL compatibility (including PostgreSQL Forced Row-Level Security via `pilot.tenant`).
3. Use `scoped()` and `record()` for every tenant-owned query and derive `business_id` from verified membership.
4. Never infer absent quantities, never silently copy catalogue units into customer input, and never invent product IDs.
5. Keep human approval mandatory before final order approval, and preserve immutable approved snapshots.
6. Keep secrets in backend environment variables; only `NEXT_PUBLIC_API_URL` belongs in the static frontend build.
7. Update `PROJECT_STATUS.md` and `TASKS.md` at major milestones and handoffs.
