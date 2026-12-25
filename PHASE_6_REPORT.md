# OrderPilot AI — Phase 6 Engineering Report (Initial)

**Date:** 25 December 2026  
**Status:** Implemented and verified locally (live TallyPrime desktop voucher import remains unverified until tested in an isolated TallyPrime test company)  

## 1. Configurable Export Mapping Profiles
- Added Alembic migration [v6_tally.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/migrations/versions/v6_tally.py) creating `export_profiles` with PostgreSQL Forced Row-Level Security (`pilot.tenant`).
- Added `GET /export-profiles` and `POST /export-profiles` (owner-only) in [tally.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/tally.py) supporting:
  - `voucher_type` (default `Sales Order`)
  - `default_ledger` & per-customer `ledger_map`
  - `unit_map` (e.g., `coil -> COIL`)
  - `column_map` & `gst_enabled` (`HSN/SAC`, `GST %` from product details)

## 2. TallyPrime Excel & Sales Order XML Export
- `POST /orders/{key}/tally-excel` (`?profile_id=...`): Generates a TallyPrime-oriented voucher Excel workbook from immutable approved product snapshots.
- `POST /orders/{key}/tally-xml` (`?profile_id=...`): Generates XML-escaped (`xml.sax.saxutils.escape`) TallyPrime `Sales Order` voucher XML (`<ENVELOPE><HEADER><TALLYREQUEST>Import Data</TALLYREQUEST></HEADER>...`).
- Preserves approval gates (`409` if not `Approved`), records `Export` + `Audit` entries, and enforces tenant isolation.
- Added `TallyPrime Excel` and `Tally XML` export buttons for approved orders in [page.tsx](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/frontend/app/page.tsx).

## 3. Verification
- [test_phase6.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/test_phase6.py): Passed on both SQLite and PostgreSQL 17.12 (negative auth checks for `operator`/`viewer`, cross-tenant isolation, unapproved `409` guard, Excel workbook cell verification, and XML parsing verification).
- **Unverified:** Real end-to-end import into a live TallyPrime desktop test company.
