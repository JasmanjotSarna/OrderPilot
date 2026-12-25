# OrderPilot AI — Phase 5C, 5D, 5E Implementation Plan

**Date:** 25 December 2026  

## Architecture Integration
- Reuses existing FastAPI + SQLAlchemy 2.1 + Alembic + PostgreSQL Forced RLS (`pilot.tenant`) + SQLite compatibility.
- Reuses `electrical.py` and `parse()` for Hinglish quotation enquiry extraction.
- Reuses `pypdfium2` + `Pillow` for PDF visual rendering/inspection and `openpyxl` for Excel price list exports.

## Schema Additions (`v8_sales_workspace.py`)
1. `business_profiles` — Legal/trading info, GSTIN/PAN, addresses, masked banking details, brand colours/tagline/signatory, document defaults.
2. `document_sequences` — Atomic per-business yearly numbering (`QT-2026-0001`).
3. `price_lists` — Dealer/distributor/customer-specific selling price lists and quantity tiers.
4. `quotations` — Full lifecycle (`Draft`, `Finalized`, `Sent`, `Revision Requested`, `Accepted`, `Rejected`, `Expired`, `Converted to Order`, `Cancelled`), immutable issued snapshots, revision chains (`-R1`, `-R2`), and order conversion traceability.
5. `catalogue_booklets` — Saved booklet configurations across 5 templates (`editorial`, `wholesale`, `compact_price`, `visual_grid`, `promotional`).

## Modules
- `backend/api/finance.py` — Pure `Decimal` quotation calculation engine, amount-in-words (Indian numbering: Lakhs/Crores), and owner-only margin/profit calculator.
- `backend/api/pdf_studio.py` — 4 Quotation PDF templates (`executive`, `modern`, `compact_trade`, `showcase`) and 5 Product Booklet PDF templates (`editorial`, `wholesale`, `compact_price`, `visual_grid`, `promotional`) with strict exclusion of private purchase costs/margins.
- `backend/api/sales.py` — Business Profile, Price Lists, Quotations, Revisions, Margin, Conversion, Booklet Studio, and Excel price list export endpoints.
- `backend/api/pilot.py` — Extended with quotation creation, duplication, 5% discount margin impact, expiring/high-value quotation filters, and booklet generation commands.
- `frontend/components/quotations.tsx` & `frontend/components/booklets.tsx` & `frontend/components/business-profile.tsx` — Split-screen quotation editor with live preview, Booklet Studio, Price Lists, and Business Profile with live letterhead preview.
