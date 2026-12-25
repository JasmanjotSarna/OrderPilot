# OrderPilot AI — Product & UX Audit

**Audit Date:** 25 December 2026  
**Audited Build:** Phase 6 Initial (`d0de173`)  
**Method:** Live Playwright Edge inspection across `1920x1080`, `1440x900`, `1366x768`, `1024x768`, and `390x844` on the seeded demo workspace (`ORDERPILOT_DEMO=1`), plus full source review of [page.tsx](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/frontend/app/page.tsx) and [main.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/main.py).

## 1. Baseline Visual & Technical Findings

- **Console Errors:** `0` across all 5 viewports and inspected routes.
- **Horizontal Overflow:** `0` (`document.documentElement.scrollWidth <= window.innerWidth` passed on all 5 viewports, including `390x844`).
- **Before Screenshots Captured:**
  - `evidence/before/dashboard_1920x1080.png`, `dashboard_1440x900.png`, `dashboard_1366x768.png`, `dashboard_1024x768.png`, `dashboard_390x844.png`
  - `evidence/before/new_order_1440x900.png`, `orders_1440x900.png`, `review_1440x900.png`, `catalogue_1440x900.png`

## 2. Specific UX & Functional Weaknesses Observed

1. **Flat Navigation & Missing Operational Views:**
   - Only 5 flat sidebar items (`Dashboard`, `New order`, `Product catalogue`, `Order history`, `Settings`).
   - Missing collapsible sidebar, `Ctrl+K` global command search, pending review badge, notification centre, breadcrumbs, dark/light theme toggle, and keyboard shortcut help.
   - No dedicated `Customers` intelligence view, `Needs Review` inbox, `Catalogue Health` view, or `Onboarding` checklist.
2. **Dashboard Lacks Financial & Triage Actionability:**
   - KPI cards (`Total orders`, `Pending approvals`, `Approved orders`, `Unmatched products`) are non-interactive and lack `Orders today`, `Verified order value (₹)`, and `Processing failures`.
   - No `Needs Attention` triage links (missing quantities, unmatched lines, spec conflicts, incomplete pricing) and no `Top products` / `Top customers` analytics.
3. **New Order Friction:**
   - File upload uses a plain browser `<input type="file">` at the bottom with no drag-and-drop, no `Ctrl+V` clipboard screenshot paste, no attachment preview before extraction, no searchable recent customer picker, no local draft autosave/recovery, and no duplicate order warning.
4. **Order Review Bottlenecks:**
   - Left source panel (`32%`) is fixed (not collapsible/resizable).
   - Action buttons (`Reject`, `Save changes`, `Approve order`) sit only at the bottom of a long scrolling list instead of a sticky action bar.
   - No `Previous Issue` / `Next Issue` jump navigation.
   - No **Smart Clarification Assistant** to generate ready-to-copy Hindi/Hinglish/English WhatsApp messages for missing specs/quantities.
   - No **Repeat Order**, **Order Revision**, or **Order Confirmation PDF** download.
5. **Customer & Catalogue Gaps:**
   - Customer profiles lack contact details (`contact_person`, `phone`, `email`, `address`, `notes`), order history drilldown, and last approved selling prices.
   - Catalogue lacks actionable **Catalogue Health** filters (missing prices, missing units, inactive items).

## 3. Prioritized Transformation Plan

- **P0:** Design system tokens & light/dark theme -> Grouped collapsible sidebar + `Ctrl+K` search + breadcrumbs -> Drag/drop & `Ctrl+V` New Order with draft recovery & duplicate check -> 40/60 collapsible split-screen Order Review with sticky bar, issue jumper, and Smart Clarification Assistant.
- **P1:** Operational Dashboard with clickable KPIs & `₹` verified value -> Customer profiles & Repeat Order -> Order Revision diff workflow -> Catalogue Health -> Order Confirmation PDF -> 8-step Onboarding checklist -> Mobile touch/camera polish.
