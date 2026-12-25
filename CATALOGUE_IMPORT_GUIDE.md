# Catalogue import guide

Sign in as the owner of the intended business. Choose Product catalogue → Import catalogue → Download template. Keep a database backup before bulk updates. Use a test workspace and fictional products first.

1. Supply a values-only XLSX or CSV. Use a single header row and one product per subsequent row. Select the correct worksheet. The upload goes to FastAPI for validation, separate from order attachments. The import log retains summary and correction data, without the original workbook.
2. Map SKU and Product Name. Keep codes as text so leading zeros survive spreadsheet editing. Item Code and Part Number can map to SKU. Stock Item and Name of Item can map to Product Name. Check ambiguous columns manually. Company can identify a supplier and MRP can differ from the selling price. Neither is automatically assigned.
3. Optionally map brand, category, subcategory, description, unit, selling price, purchase price, GST, HSN, barcode, stock, minimum order, aliases, specifications, pack and active status. Use a vertical bar between aliases. Owner confirmation explicitly approves mapped aliases for this business. Review prices in rupees, e.g. 125.50. A blank field preserves an existing value. Stock and minimum order are reference metadata. No inventory movement, tax calculation or unit conversion occurs.
4. Choose add only, update only, add and update, skip duplicates or review conflicts. In skip mode existing SKUs and duplicate file SKUs are skipped. Review mode asks before overwriting changes. Changes to identity, specifications, aliases, pack or unit require a decision even under upsert.
5. Validate the preview. Inspect the mapped fields and changes. Use Issues only and the page buttons. For a repeated SKU choose one eligible row to add or update and skip the rest. Correct invalid barcodes, conflicting aliases, units and ratings in the source file and reload. Revalidate after decisions or mapping changes.
6. Confirm only after checking the counts. Unresolved review rows prevent submission. Errors and skips are excluded. Eligible rows commit together. Replaying the same confirmed input returns the original receipt. If the catalogue changes during review, refresh the preview before trying again.
7. Open Import history for recent summaries and correction workbooks. Search the resulting catalogue by SKU and inspect a product. Edit or remove approved aliases in its product form. Never assign an uncertain alias to force a match.

Limits are 5 MiB decoded, 5,000 data rows, 64 columns, four million cell characters and 200 characters per mapped value. A request including base64 and decisions must fit 7,500,000 bytes. Split oversized files. Macros, Excel formulas, external links and unsupported document content are rejected by validation. CSV supports comma, semicolon and tab separators. Avoid leading formula characters. Export a clean values-only copy if the source workbook is rejected.

## Reproduce the fictional import on Windows

From the repository root run the following in PowerShell. The script uses in-memory SQLite. Its workbook has 500 distinct products plus a duplicate SKU. Select Add on row 2 and Skip on row 3, then revalidate. Run the browser test with the static build available and port 3000 free. It serves the UI temporarily and uses its own in-memory API.

```powershell
New-Item -ItemType Directory -Force load/private | Out-Null
Set-Location backend
..\.venv\Scripts\python.exe evaluate.py ../load/private/sample.xlsx
..\.venv\Scripts\python.exe phase4_browser.py
```

The test uses Playwright with installed Microsoft Edge. For an older catalogue, back up and stop writers first. With the correct backend environment run `..\.venv\Scripts\python.exe -m api.manage reindex --business 1` from backend. Replace 1 with the authorized business ID. This creates normalized terms for pre-upgrade records. The web application always derives its business from verified membership.
