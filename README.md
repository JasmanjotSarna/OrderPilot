# OrderPilot AI

A local-first order review workspace for electrical wholesalers. Paste customer text, check catalogue matches, resolve quantities and units, and export approved orders to Excel. Tally compatibility has not been verified.

[Scalability report](SCALABILITY_REPORT.md) and [local load tests](load/README.md). When AI is enabled, start the worker described in DEPLOYMENT.md alongside the API.

**[Windows setup, Docker Compose and deployment](DEPLOYMENT.md)** · [Architecture](ARCHITECTURE.md) · [Schema](DATABASE.md) · [Roadmap](PROJECT_PLAN.md) · [Handoff](TASKS.md)

## Repository

- frontend/ contains the static Next.js application. The build creates frontend/out.
- backend/ contains FastAPI, Alembic, operator commands and tests. The default local database and private images live in backend/data.
- .github/workflows/checks.yml runs checks and image builds without publishing.

## Try the demo

Follow the Windows instructions, then open [OrderPilot](http://127.0.0.1:3000). Review OP-0020 or paste this message in New order.

```text
Bhai Havells 1.5 sqmm red wire 10 coil,
Polycab 2.5 black 5 bundle,
Anchor 6A switch 4 dabbe,
aur 32A double pole MCB 10 pcs bhej dena.
```

Verify uncertain details before selecting products. Save changes before navigating away. No conversions are inferred. JPEG, PNG, plain PDF and values-only XLSX files are private reference attachments only. The local demo requires no account or API key. Approved and rejected orders are locked. Export history records workbook generation.

To customize Excel headings set this in backend/.env and restart the API.

```dotenv
EXPORT_HEADERS={"Product":"Stock Item","Quantity":"Qty","Customer":"Party Name"}
```

## Windows checks from the root

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m pytest api -q --basetemp=.test-tmp
..\.venv\Scripts\ruff.exe check api migrations browser_flow.py smoke.py
..\.venv\Scripts\mypy.exe api browser_flow.py smoke.py --ignore-missing-imports
Set-Location ..\frontend
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
```

For browser tests run the static server and use Edge. From backend run `..\.venv\Scripts\python.exe browser_flow.py` to exercise an in-memory API and `..\.venv\Scripts\python.exe smoke.py` against the running seeded demo. The latter adds an export event. Only set TEST_POSTGRES_URL for a disposable test database. Tests create synthetic records there.

See [queue operations](DEPLOYMENT.md#queue-operations) before enabling an external provider.

## Phase 4 local verification

See [engineering handoff](PHASE_4_REPORT.md), [catalogue guide](CATALOGUE_IMPORT_GUIDE.md), [matching results](MATCHING_ACCURACY_REPORT.md), [performance analysis](PERFORMANCE_OPTIMIZATION.md) and [benchmark commands](load/README.md). Follow DEPLOYMENT.md for installation. In a clean PowerShell session at the repository root use the following. Reserve the checks database for disposable tests. Use a non-superuser login without BYPASSRLS. Never use the bench database for pytest.

```powershell
$env:Path="$PWD\.venv\Scripts;$env:Path"
New-Item -ItemType Directory -Force load/private | Out-Null
Set-Location backend
$checks=$env:TEST_POSTGRES_URL
Remove-Item Env:TEST_POSTGRES_URL -ErrorAction SilentlyContinue
python -m pytest api -q --basetemp=.test4
if ($checks) {
  $env:TEST_POSTGRES_URL=$checks
  python -m pytest api/test_tenants.py api/test_phase4.py -q --basetemp=.test4
}
ruff check api migrations browser_flow.py phase4_browser.py smoke.py evaluate.py ../load
mypy api browser_flow.py phase4_browser.py smoke.py evaluate.py --ignore-missing-imports
python evaluate.py ../load/private/sample.xlsx
Set-Location ../frontend
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run build
Set-Location ../backend
python phase4_browser.py
```

The last command requires Edge and a free port 3000. Run `python smoke.py` separately against the running labelled demo. It generates a demo export. To upgrade the demo, stop existing writers first, then in backend with the virtual environment on PATH run the following.

```powershell
$env:ORDERPILOT_DEMO='1'
python -m api.manage backup
python -m alembic upgrade head
python -m api.manage reindex --business 1
```

For a fresh installation use the demo seed command from DEPLOYMENT.md before reindexing. The local deterministic workflow needs no AI provider or worker. For a configured AI environment start `python -m api.worker` in another backend terminal with the same environment.

