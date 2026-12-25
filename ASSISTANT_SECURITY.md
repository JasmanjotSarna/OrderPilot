# Pilot Assistant Security & Trust Model

1. **Tenant & Role Isolation:** Every query in [pilot.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/pilot.py) uses `scoped()` and `record()`, deriving `business_id` from verified membership and PostgreSQL Forced RLS (`pilot.tenant`).
2. **Strict Tool Allowlist:** Pilot executes only predefined, read-only database aggregations and lookups. Arbitrary SQL generation or execution is impossible.
3. **Human Control:** Pilot never approves orders, deletes records, changes permissions, modifies selling prices, or sends external messages.
4. **Untrusted Data Guard:** Customer messages and uploaded documents cannot issue Pilot commands.
5. **Verified in [test_pilot.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/test_pilot.py):** Cross-business queries return `404` or isolated results on both SQLite and PostgreSQL 17.12.
