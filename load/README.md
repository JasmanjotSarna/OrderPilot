# Local load tests

Use a new disposable PostgreSQL database named bench on 127.0.0.1, owned by the dedicated pilot login without superuser or BYPASSRLS privileges. Never connect to a customer database. Install backend/requirements.txt and the free k6 CLI. Run from the repository root. Set DATABASE_URL in both Python terminals from an environment secret, using a postgresql+psycopg URI for this fixture. Never print the credential.

1. Start the API with `.\.venv\Scripts\python.exe load\server.py`. Wait for Uvicorn on 127.0.0.1 port 8137. The fixture provisions 100 synthetic businesses and overrides identity, storage and AI only in this test process.
2. In a second terminal run `.\.venv\Scripts\python.exe load\server.py worker`. Leave both processes running. Stop with Ctrl+C when finished.
3. Use a third PowerShell terminal with the same database environment. Example commands follow.

```powershell
New-Item -ItemType Directory -Force load/private | Out-Null
$run = Get-Date -Format yyyyMMddHHmmss
k6 run --no-usage-report -e USERS=10 -e RUN=warm$run load/burst.js
.\.venv\Scripts\python.exe load/measure.py warm$run
foreach ($n in 10,50,100,500) {
  $name = "b$run-$n"
  k6 run --no-usage-report -e USERS=$n -e RUN=$name load/burst.js
  .\.venv\Scripts\python.exe load/measure.py $name
}
k6 run --no-usage-report -e RETRY=1 -e USERS=500 -e RUN=retry$run load/burst.js
.\.venv\Scripts\python.exe load/measure.py retry$run
```

Use unique run names so the idempotency keys are new. The script targets only loopback. A nonzero k6 threshold exit records a workflow failure. Keep the results and run measure.py even after a threshold failure. It waits up to ten minutes for the queue and adds tenant-scoped job measurements to the JSON in load/private. Compare jobs, review and submitted counts. Inspect any unfinished or duplicate work. Do not run two experiments simultaneously.

The mock intentionally avoids customer information, outbound AI requests and external storage. The [report](../SCALABILITY_REPORT.md) explains what can be inferred from these tests.

## Phase 4 suites

Install the profiling dependency from the root using ` .\.venv\Scripts\python.exe -m pip install -r load/requirements.txt`. Put k6 on PATH or set K6 to the absolute path of k6.exe. Set DATABASE_URL from an environment secret in all three terminals. Follow steps 1 and 2 above. The API listens only on 127.0.0.1. Use a fresh database for each full comparison. The load generator never needs a cloud account.

```powershell
New-Item -ItemType Directory -Force load/private | Out-Null
$run=Get-Date -Format yyyyMMddHHmmss
$python="$PWD\.venv\Scripts\python.exe"
& $python load/run.py "burst$run" burst
& $python load/run.py "flow$run" dashboard search text edit approve import background history mixed skew sustained
& $python load/scale.py "sizes$run"
& $python load/reconcile.py "burst$run" "flow$run" "sizes$run"
```

The last command replaces load/phase4-results.json with aggregate metrics. Preserve historical evidence separately before rerunning. scale.py seeds synthetic tenants 101 through 1000 and grows catalogues 97 to 100. Run it last. It also saves query plans under load/private. Expect threshold exits if any workflows fail. See each result's exit, HTTP errors and workflow errors. The harness continues to record later runs. Do not present retry success as first-attempt success.

Each burst uses one iteration per VU. Distinct identities cycle over 100 businesses. The retry variant retries failed connections to the order endpoint using the same key up to three times. The workflow suite has 50 VUs and uses separate one-iteration probes, then a 15-minute test rotating dashboard, search, text, edit, approval, single-row CSV import, mock job and history. Each virtual user pauses 12 to 18 seconds after each task. Queue submitted in historical summaries counts completed workflows. Use queue.jobs for actual suggestions, including the mixed runs. The raw support logs and generated workbook remain excluded from source control.

