# OrderPilot AI — Customer Workflow Report

**Date:** 25 December 2026  

## End-to-End Workflows Verified

1. **Automated Browser Workflow (`phase4_browser.py`):**
   - Isolated business provisioning, 500-product bulk catalogue import, SKU search, Hinglish order extraction, manual product selection, quantity correction, business alias approval & reuse, order approval, Excel export + workbook inspection, reload persistence, and cross-tenant isolation (`Browser flow passed`).
2. **Backend UX & Tally Workflow (`test_ux.py`, `test_phase6.py`):**
   - Verified on both **SQLite** (`31 passed`) and **PostgreSQL 17.12** (`26 passed`):
     - Catalogue health counts (`missing_prices`, `missing_units`, `missing_brands`).
     - Duplicate order detection (`POST /orders/check-duplicate`) & cross-tenant isolation.
     - Smart Clarification generation (`POST /orders/{id}/clarification` in Hinglish/Hindi/English).
     - Customer profile edit (`PUT /customers/{id}`), frequent products, and last approved prices (`GET /customers/{id}`).
     - Repeat order (`POST /orders/{id}/repeat`) and Order Revision (`POST /orders/{id}/revise`).
     - Order Confirmation PDF (`POST /orders/{id}/confirmation-pdf`, valid 1-page PDF).
     - TallyPrime Excel & Tally XML export (`POST /orders/{id}/tally-excel`, `POST /orders/{id}/tally-xml`).
3. **Unverified External Workflows:**
   - Live TallyPrime desktop voucher import.
   - Live Gemini / Ollama / Supabase Auth & Storage integrations (mocked/offline).
