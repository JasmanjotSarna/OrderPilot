# OrderPilot AI — Phase 5 Engineering Report

**Date:** 25 December 2026  
**Status:** Implemented and verified locally (external AI keys & Supabase hosted integration remain unverified without live credentials)  

## 1. Document Extraction & OCR Pipeline
- **New Modules:**
  - [extraction.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/extraction.py): `classify_input()`, `preprocess_image()`, `run_ocr_on_image()`, `extract_document()`.
  - [ai_providers.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/ai_providers.py): strict `ExtractedOrder` / `ExtractedLine` Pydantic schemas, `zero_spend_enabled()`, `provider_health()`, `estimate_cost_micro_usd()`, and untrusted-data-isolated Gemini/Ollama adapters.
- **Supported Input Formats:**
  - Plain text & WhatsApp messages (`POST /orders`)
  - CSV purchase orders (`text/csv`, deterministic header mapping)
  - XLSX purchase orders (`application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`, deterministic `openpyxl` parsing)
  - Digital PDFs (`pypdf` per-page text extraction)
  - Scanned / multi-page PDFs (`pypdfium2` bounded up to 10 pages + local CPU `RapidOCR`)
  - JPG / PNG images & WhatsApp screenshots (EXIF orientation correction, resolution & blur/contrast warnings, autocontrast, local CPU `RapidOCR`)
- **API Endpoints:**
  - `POST /orders/extract`: validates upload (<= 5 MiB), classifies and extracts order lines, matches against catalogue + customer aliases, stores attachment, and creates reviewable order.
  - `GET /ai/health`: reports configured provider, effective provider, global zero-spend switch (`AI_ZERO_SPEND`), local OCR/PDF renderer availability, and business opt-in.

## 2. Advanced Hinglish & Indian Trade Language
- Updated [electrical.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/electrical.py):
  - Devanagari numerals (`०-९`) and common Hindi trade terms (`डब्बे`, `पेटी`, `स्विच`, `सॉकेट`, `तार`, `बल्ब`, `एम्पियर`, `लाल`, `काला`, `नीला`, `हरा`, `सफेद`).
  - Quantity corrections (`"sorry 10 nahi 15 karna"`).
  - Line cancellations (`"12W cancel kar dena"`).
  - Shared quantities (`"Polycab 2.5 red black blue 5-5 coil"` -> 3 separate colour lines).
  - Inheritance (`"blue bhi same"`).
  - Rate/instruction note filtering (`"Rate purana lagana"`).

## 3. Split-Screen Order Review UX
- Updated [page.tsx](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/frontend/app/page.tsx):
  - Added document upload (`JPG`, `PNG`, `PDF`, `XLSX`, `CSV`) directly on the New Order screen.
  - Added Zoom (`-`, `100%`, `+`) and Rotate (`90°`) controls for image attachment previews in the left pane.
  - Added `Approve customer alias` action (when customer is present) and `Undo unsaved` button in the right pane.
  - Passed `customer` context into `/match` (`Rematch`).

## 4. Phase 5 Evaluation Results (Synthetic Fixtures)
Run via `..\.venv\Scripts\python.exe evaluate_phase5.py`:
- `text`: 20 docs, `40/40` lines (100.0%), `0.5 ms` avg
- `csv`: 10 docs, `20/20` lines (100.0%), `0.4 ms` avg
- `xlsx`: 10 docs, `20/20` lines (100.0%), `31.8 ms` avg
- `image` (local RapidOCR): 10 docs, `20/20` lines (100.0%), `4391.7 ms` avg
- `scanned_pdf` (local pypdfium2 + RapidOCR): 5 docs, `10/10` lines (100.0%), `6346.6 ms` avg
- **Note:** All Phase 5 OCR/document metrics above are from synthetic local fixtures; real-world handwritten/blurry WhatsApp photos will require pilot validation.
