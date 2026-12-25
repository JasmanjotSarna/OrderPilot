# OrderPilot AI — Project Status

**Last Updated:** 25 December 2026  
**Active Agent:** Antigravity  

## Product Vision
OrderPilot AI is an intelligent B2B SaaS order desk for Indian electrical wholesalers and distributors (starting in Jaipur & Delhi NCR). It converts unstructured customer orders (WhatsApp text, screenshots, photos, PDFs, Excel/CSV) into verified, structured, Tally-compatible sales orders with mandatory human approval.

## Current Architecture
- **Frontend:** `frontend/` — Next.js 16 static export (`out/`), TypeScript, Tailwind CSS. Only `NEXT_PUBLIC_API_URL` in static UI.
- **Backend:** `backend/` — FastAPI, SQLAlchemy 2.1, Pydantic 2.14, Alembic 1.20, Python 3.14.
- **Extraction & OCR:** `backend/api/extraction.py` (CSV/XLSX/digital PDF deterministic parsers, Pillow preprocessing, `pypdfium2` + `rapidocr-onnxruntime` local CPU OCR), `backend/api/ai_providers.py` (strict schemas, zero-spend switch, Gemini/Ollama adapters).
- **Database:** SQLite (`backend/data/demo.db`, `orders.db`) and PostgreSQL 17.12 with Forced Row-Level Security (`pilot.tenant`). Migrations: `eeb3a0df6c9c_initial.py` -> `v2_queue.py` -> `v4_catalogue.py` -> `v5_phase45.py` -> `v6_tally.py` -> `v7_ux.py` -> `v8_sales_workspace.py`.

## Last Verified Milestone
- **Commercial SaaS Transformation & Stage 1 Engineering Fixes** — Public marketing website (`/` with 5-scene scroll-driven story + first-visit logo animation), original OrderPilot SVG mark & geometric Pilot companion, interactive sandbox (`/demo`), pricing (`/pricing`), split-screen auth (`/login`, `/signup`), onboarding (`/onboarding`), legal pages (`/privacy`, `/terms`), dual-mode Pilot AI (`POST /pilot/public` + multi-turn `POST /pilot/ask`), and authenticated workspace (`/app`) verified locally on 25 Dec 2026.

## Current Test Results (25 Dec 2026)
- **SQLite pytest suite:** `34 passed`
- **PostgreSQL 17.12 integration suite:** `29 passed` (`test_tenants.py`, `test_phase4.py`, `test_phase4_5.py`, `test_phase5.py`, `test_phase6.py`, `test_ux.py`, `test_pilot.py`, `test_sales_workspace.py`)
- **Ruff & Mypy:** `All checks passed!` / `0 errors` across 27 source files (`mypy api --ignore-missing-imports`)
- **Frontend (`npm run lint`, `tsc --noEmit`, `npm run build`):** Passed (12 static routes including `/icon.svg`)
- **Playwright multi-viewport capture (`after_screenshots.py`):** Passed across 6 viewports (`1920x1080`, `1440x900`, `1366x768`, `1024x768`, `390x844`, `360x800`) with `OVERFLOWS: []`, scroll video (`evidence/after/homepage_scroll.webm`), and Pilot open-state captures
- **SQLite backup & restore drill (`manage.py restore-check`):** `RESTORE_OK`
- **Evaluations:** `evaluate.py` (100% Top-1/Top-3, 0 wrong/invented/leak), `evaluate_challenge.py` (320 orders, 40/40 customer aliases, 0 leaks/invented/conflicts), `evaluate_phase5.py` (100% line recall across text/CSV/XLSX/PNG/scanned PDF synthetic fixtures).

## Remaining / Unverified External Items
- Live Gemini / Ollama API calls (blocked/untested without external API key or running Ollama daemon; `AI_ZERO_SPEND=1` verified).
- Live Supabase Auth, private Storage, and hosted deployment (requires deployment authorization).
- Phase 6 (TallyPrime voucher template import/export verification) — next planned phase.

## Local Startup Commands (Windows PowerShell)
```powershell
# Backend API (Demo Mode)
Set-Location 'C:\Users\jasma\Downloads\Order Pilot AI\backend'
$env:ORDERPILOT_DEMO='1'
..\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000

# Frontend Static Server
Set-Location 'C:\Users\jasma\Downloads\Order Pilot AI\frontend'
..\.venv\Scripts\python.exe -m http.server 3000 --bind 127.0.0.1 --directory out
```
