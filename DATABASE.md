# Database schema

The baseline migration is backend/migrations/versions/eeb3a0df6c9c_initial.py. Alembic tracks the revision in alembic_version. Run commands from backend. Create future revisions with `python -m alembic revision --autogenerate -m "description"` against a disposable development database. Review custom indexes and dialect differences manually. Exercise upgrades on both engines and back up before using `python -m alembic upgrade head`.

| Table | Important fields and constraints |
| --- | --- |
| businesses | Integer ID, name, AI opt-in |
| memberships | Composite primary key of business_id and verified subject, role |
| products | Business, ID, SKU, name, brand, unit, price, JSON aliases, demo flag. Unique business plus lower(SKU) |
| customers | Business, ID, name and demo flag. Unique name per business |
| orders | Business, ID, optional customer, original text, UTC created, status, JSON lines and demo flag |
| exports | Business, ID, order, generation timestamp |
| attachments | Business, random object ID, order, validated MIME and creation time |
| audit | Business, actor, action, target identifier, UTC timestamp |
| usage | Business, provider, reserved micro-USD, reported tokens, outcome, UTC timestamp |

Business references are required. Composite foreign keys bind orders to the correct customer and exports and attachments to the correct order. Scoped product lookup validates JSON line IDs. Approval stores product snapshots so later catalogue edits do not change the export. Lines carry the revision used for optimistic review checks. All timestamps use UTC ISO strings. Attachment bodies live outside SQL.

Local files are backend/data/orders.db and backend/data/demo.db. Import the original single-business files into an empty new database using the procedure in [DEPLOYMENT.md](DEPLOYMENT.md). Never point Alembic at a legacy file. PostgreSQL should use its own dedicated database with no direct browser access.

## Revision v2_queue

- jobs stores tenant-scoped idempotency keys, a bounded candidate snapshot, timestamps, attempts, status, token total and provider duration.
- product_terms maps normalized SKU, name and approved aliases to product IDs within each tenant. The upgrade backfills existing catalogues.
- receipts deduplicates submissions, records upload authorizations and supports indexed per-business rolling quotas.
- lanes, dispatch and capacity are global scheduling metadata. They contain no descriptions, product names, customer details or secrets.
- Composite indexes support tenant-specific order status, creation time, catalogue filters, attachment and export joins, job lookup and quotas.
- PostgreSQL uses ENABLE and FORCE ROW LEVEL SECURITY on all business-owned tables and a transaction-local tenant setting. Access still requires backend membership checks. Use a dedicated non-superuser without BYPASSRLS. Take backups with a trusted database backup role able to capture every tenant or use managed snapshots. A scoped application connection is unsuitable for full backups.

The migration deliberately refuses a destructive downgrade. Restore a pre-upgrade snapshot for rollback.

## Revision v4_catalogue

Run application initialization with the intended backend environment and backup first. Alembic upgrades from v2_queue. Existing products receive version 1 and an empty details object. Barcode is nullable and unique per business. Details contain optional catalogue fields with purchase price excluded from returned product snapshots. Import logs contain a business-bound fingerprint, creation time, summary and issue rows. The imports table has forced PostgreSQL RLS and a tenant/time index. Restore a pre-upgrade backup to reverse the migration.

The order timeline index is (business_id, created, id). Catalogue paging uses (business_id, id). Product terms retain their tenant, term and product key with additional normalized terms prefixed by @. Run the reindex command in [the guide](CATALOGUE_IMPORT_GUIDE.md) for existing catalogues during a maintenance window. Existing raw terms still support exact lookups. Substring search may scan a tenant's catalogue. The search term index primarily helps exact matches.

Import history and alias audit metadata have separate lifetimes from uploaded files. Attachment purge does not purge order snapshots, imports or backups. Apply a business retention policy to those records before hosting. Local backup instructions and PostgreSQL restore guidance are in DEPLOYMENT.md.

