# Deployment and operations

These instructions are for an authorized future rollout. No cloud resources are required for local use. Use synthetic records throughout development and staging.

## Local Windows

Use Python 3.14 and Node 24. In PowerShell start from the repository root. First installation needs network access to download free packages.

```powershell
Set-Location 'C:\Users\jasma\Downloads\Order Pilot AI'
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Set-Location frontend
npm.cmd ci
$env:NEXT_TELEMETRY_DISABLED='1'
npm.cmd run build
```

Terminal 1 runs the API. Skip seeding on subsequent starts. Choose ORDERPILOT_DEMO=0 and omit seeding for an empty local business. No .env file is required. For overrides copy backend/.env.example to backend/.env. Existing environment variables take precedence.

```powershell
Set-Location 'C:\Users\jasma\Downloads\Order Pilot AI\backend'
$env:ORDERPILOT_DEMO='1'
..\.venv\Scripts\python.exe -m api.seed
..\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Terminal 2 serves the static application.

```powershell
Set-Location 'C:\Users\jasma\Downloads\Order Pilot AI\frontend'
..\.venv\Scripts\python.exe -m http.server 3000 --bind 127.0.0.1 --directory out
```

Open [the local UI](http://127.0.0.1:3000) and check [API health](http://127.0.0.1:8000/health). Use Ctrl+C to stop each terminal. For frontend development use npm.cmd run dev instead of the static server.

### Existing Phase 1 files

Keep original demo.db and orders.db at repository root. Stop the old servers. Run these commands from backend with the matching demo flag **instead of seeding**. The importer reads the old file in read-only mode and refuses populated targets. This workspace already has an imported demo.

```powershell
$env:ORDERPILOT_DEMO='1'
..\.venv\Scripts\python.exe -m api.manage import-legacy
..\.venv\Scripts\python.exe -m api.manage backup
```

### Optional Docker Compose

From the root run `docker compose up --build`. This defaults to an empty local database in a named volume. For demo set ORDERPILOT_DEMO=1 before starting and run `docker compose exec api python -m api.seed` once. Use `docker compose down` to stop. The local compose file binds only loopback. Do not publish it.

## Staging

Use separate test resources and fictional users. Get authorization before provisioning or publishing anything. Do not attach cloud adapters to the demo database.

1. Use a dedicated PostgreSQL database and application login with migration rights and without superuser or BYPASSRLS privileges. Use a dedicated database and avoid exposing it through the Data API. Require TLS for remote connections. Keep application tables inaccessible to browser roles. Configure a separate Supabase Auth project with email/password users and a [private Storage bucket](https://supabase.com/docs/guides/storage/buckets/fundamentals). Allow server access and scoped signed uploads only. Set the private bucket size limit to 5 MiB. Permit JPEG, PNG, PDF and XLSX uploads and the application/octet-stream sanitized copies. Configure browser PUT access from the frontend origin. Do not add public or authenticated direct-read policies.
2. Configure a [Render FastAPI service](https://render.com/docs/deploy-fastapi) with root backend, Docker runtime and health path /health. The image listens on PORT. For native Python use Python 3.14, build with `pip install -r requirements.txt` and start with `python -m uvicorn api.main:app --host 0.0.0.0 --port $PORT`. Run a single instance during schema changes. Startup runs Alembic upgrade head. Do not rely on hosted local disk.
3. Enter the following environment values in the backend secret manager. Never commit real secrets. Use a PostgreSQL URL with URL-encoded credentials. The storage key is the server-only Supabase service_role JWT. The auth adapter verifies the current account through [Supabase Auth](https://supabase.com/docs/reference/javascript/auth-getuser).
4. Configure [Cloudflare Pages static Next.js](https://developers.cloudflare.com/pages/framework-guides/nextjs/deploy-a-static-nextjs-site/) with root frontend, Node 24, build command `npm ci && npm run build` and output directory out. Set NEXT_PUBLIC_API_URL to the HTTPS API origin without a trailing slash and rebuild after changing it. Only this public address belongs in the frontend. Keep staging and production origins separate. Never whitelist wildcard previews.
5. After migrations, provision two test businesses with different Supabase user UUIDs. Test sign-in with business ID, viewer restrictions, cross-business denial, attachment lifecycle, review and Excel. Confirm the private bucket cannot be accessed directly. Verify PostgreSQL backup restoration and run CI before promotion.

| Backend variable | Value |
| --- | --- |
| APP_ENV | staging or production |
| ORDERPILOT_DEMO | 0 |
| DATABASE_URL | PostgreSQL connection URI from the environment secret manager |
| FRONTEND_ORIGIN | Exact HTTPS Pages origin without a trailing slash |
| API_HOST | API hostname only, or use RENDER_EXTERNAL_HOSTNAME |
| AUTH_PROVIDER and STORAGE_PROVIDER | supabase |
| SUPABASE_URL | Project HTTPS origin |
| SUPABASE_PUBLISHABLE_KEY | Auth client key |
| SUPABASE_SERVICE_ROLE_KEY | Private server JWT |
| STORAGE_BUCKET | Private bucket name, default orders |
| FILE_RETENTION_DAYS | Positive integer, default 30 |
| AI_PROVIDER | off by default |

Run management commands in backend with the same environment as the API. Substitute actual UUIDs and use the business ID printed by the first command. Re-granting changes a role. To suspend access remove the membership in an authorized database transaction and disable the Auth user. Never give ordinary operators shell access.

```sh
python -m alembic upgrade head
python -m api.manage grant --name "Staging business" --user "$OWNER_UUID" --role owner
python -m api.manage grant --business "$BUSINESS_ID" --user "$OPERATOR_UUID" --role operator
python -m api.manage grant --business "$BUSINESS_ID" --user "$VIEWER_UUID" --role viewer
```

### Optional suggestions

Choose AI_PROVIDER=ollama with OLLAMA_MODEL for an already running loopback model, or AI_PROVIDER=gemini with GEMINI_MODEL and GEMINI_API_KEY. Set AI_DAILY_REQUESTS above zero. For Gemini set AI_CALL_MICRO_USD to a conservative upper bound per call and AI_DAILY_MICRO_USD to the daily allowance. One USD is one million micro-USD. Check pricing and provider limits independently before enabling. Enable the business with `python -m api.manage ai-on --business 1` and disable with ai-off. Only use authorized data. Every request needs explicit user consent. Review /ai/usage and /audit with owner credentials. Demo always requires off.

## Production gate

Use a separate production database, Supabase project, bucket, API, Pages project and secrets. Set APP_ENV=production. Require successful staging checks, reviewed migrations, deployment authorization, provider limits, TLS, controlled admin access, access log redaction, platform request limits and a tested restore before onboarding customers. Disable automatic deployments until reviewed. Roll back static assets and the API together. For incompatible migrations restore the pre-release snapshot to a fresh database and verify the previous build before switching connections.

## Backup, restore and deletion

- Schedule `python -m api.manage purge` daily in the API environment. It deletes expired attachments across businesses and records deletion events. Unavailable storage causes a failure. Alert and retry. Owners can delete individual images from order review. Reconcile storage against attachment IDs after incidents.
- For SQLite run `python -m api.manage backup` from backend with the correct demo flag. The online backup is integrity checked in data/backups. With writers stopped, separately protect data/private. Store backups encrypted with restricted permissions. Restore into a new DATA_DIR under the original filename, restore private objects, start an isolated API and verify counts, attachments and approvals before switching.
- For PostgreSQL use managed snapshots plus a restricted logical dump. Supply libpq connection variables through the environment, including PGHOST, PGDATABASE, PGUSER and PGPASSWORD. Run `pg_dump -Fc -f pilot.dump`, inspect with `pg_restore -l pilot.dump` and rehearse `pg_restore --exit-on-error --no-owner -d pilot_restore pilot.dump` against a fresh test database. Follow the [PostgreSQL backup guide](https://www.postgresql.org/docs/current/app-pgdump.html). Back up private objects separately and coordinate the restore point. Verify membership and isolation before opening access.
- Choose backup expiry and review it with business owners. Keep deletion records outside the restored snapshot and reapply deletions before restoring service. Active object deletion cannot remove historical backups or downloaded copies. Automated expiry applies to attachments only. Define order, audit and usage retention before production.

## Queue operations

For local rules-only use leave AI_PROVIDER=off. For AI use a separate terminal in backend with the same environment as FastAPI and run `..\.venv\Scripts\python.exe -m api.worker`. On Linux run `python -m api.worker`. Run migrations first and use the same database and provider settings on all workers. Do not create a hosted worker without approval. A stopped worker leaves jobs queued. Restart it to drain work and reclaim expired leases.

Set DB_POOL_SIZE and DB_OVERFLOW per process. Defaults are 12 and 8. PostgreSQL runtime credentials must enforce row-level security. The API rejects superuser and BYPASSRLS connections. The local SQLite fallback remains available. 

Set ORDER_RPM, UPLOAD_RPM and AI_RPM for business submission rates and the corresponding _DAY variables for rolling 24-hour quotas. The defaults per category are 180 per minute and 2,000 per day. Orders and AI submissions use Idempotency-Key. Reuse the same key and body on network retries. AI requests require a key. Orders accept older clients without keys but cannot deduplicate those submissions.

Set AI_CONCURRENCY (default 4), AI_ATTEMPTS (default 3 including the first attempt), AI_PROVIDER_RPM and AI_PROVIDER_TPM to fit the provider account. AI_TOKENS_PER_CALL is a conservative reservation, default 8,192. Keep it positive, above worst-case input and output tokens and within the minute ceiling. The worker records actual token usage when available. Configure provider-side limits independently and allow room for other consumers. Timeouts, HTTP 408, 429 and server errors back off exponentially. Do not use the permissive load fixture settings for live accounts.

The browser uses [Supabase signed uploads](https://supabase.com/docs/reference/javascript/storage-from-uploadtosignedurl) for hosted attachments. Never log signed URLs. Keep staging objects private. Set the bucket size cap to 5 MiB. Completion must occur within 15 minutes. Schedule the purge command to remove abandoned staging keys after three hours and expired attachments. PDF and XLSX are reference-only. Do not treat file validation as antivirus protection.
