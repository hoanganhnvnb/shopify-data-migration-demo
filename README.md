# Shopify Data Migration Tool

A Django-based ETL tool for migrating product data into Shopify through the
Admin GraphQL API. Pluggable source adapters, a source-agnostic intermediate
construct, SQLite-backed migration tracking, and explicit error handling.

## ETL Flow

```
   ┌─────────┐   ┌───────────┐   ┌──────────┐   ┌──────┐
   │ Extract │ → │ Transform │ → │ Validate │ → │ Load │
   └─────────┘   └───────────┘   └──────────┘   └──────┘
       CSV          Standard         Rules         Shopify
       JSON         Product          (10)          Admin
       REST         Variant                        GraphQL
       …                                           API
```

Every record is persisted to SQLite as a `MigratedObject` row so retries,
update mode, and reports can use the database as the source of truth.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuration

Copy `.env.example` to `.env` and fill in values:

```bash
cp .env.example .env
```

Required for a Shopify connection (not needed for `dry_run`):

| Variable | Purpose |
| --- | --- |
| `SHOPIFY_STORE_DOMAIN` | e.g. `your-store.myshopify.com` |
| `SHOPIFY_ADMIN_ACCESS_TOKEN` | private app access token |
| `SHOPIFY_API_VERSION` | e.g. `2026-01` |

Source configuration (CSV adapter):

| Variable | Default |
| --- | --- |
| `SOURCE_TYPE` | `csv` |
| `SOURCE_PRODUCTS_FILE` | `data/input/products.csv` |
| `SOURCE_VARIANTS_FILE` | `data/input/variants.csv` |
| `SOURCE_IMAGES_FILE` | `data/input/images.csv` |

`.env` is gitignored; never commit real tokens.

## Database setup

```bash
python manage.py migrate
python manage.py createsuperuser   # optional, for admin browsing
```

## Run a dry-run

Sample CSVs ship in `data/input/` and exercise both happy-path products
and validation edge cases (missing title, missing SKU, invalid price,
invalid image URL, duplicate handle, sale price greater than regular
price).

```bash
python manage.py run_migration --store demo --source csv --dry-run
```

Expected outcome with the bundled samples:

- 7 products processed
- 3 validated
- 4 failed validation
- Status: `COMPLETED_WITH_ERRORS`

## Run an import

```bash
python manage.py run_migration --store demo --source csv --import
```

Valid records are routed through `ProductImporter`. The current build
records each item as `SKIPPED` with an explanatory message — actual
Shopify writes are wired through `ShopifyClient` and the mutations in
`apps/shopify/mutations.py` but are disabled in `ProductImporter` until
a live store credential is configured.

## Export reports

```bash
python manage.py export_migration_report --job-id 1
```

Writes three CSVs to `data/output/job_<id>/`:

- `validation_report.csv` — every processed record with its status and error
- `migration_mapping.csv` — source → Shopify GID mapping
- `failed_items.csv` — only the FAILED rows

The same export can be triggered from the Django admin via the
"Export CSV reports for selected job(s)" action on `MigrationJob`.

## How mapping storage works

Each processed record is upserted into the `MigratedObject` table, keyed by
`(store, entity_type, source_id)`. The row stores:

- `target_gid` — the Shopify global ID once imported
- `checksum` — SHA256 over the canonical JSON of the standard construct;
  used by `update` mode to detect source-side changes
- `raw_data_snapshot` — full standard-construct dict as it was processed
- `status` — `VALIDATED`, `MIGRATED`, `FAILED`, or `SKIPPED`
- `error_message` — readable validation / Shopify error text

The upsert is idempotent, so re-running on the same input refreshes the
mapping row without creating duplicates.

## How error handling works

- A single failed product never aborts the job; the runner catches per-item
  exceptions and stores `MigratedObject.error_message`.
- The runner sets the final job status to `COMPLETED_WITH_ERRORS` if any
  item failed, otherwise `COMPLETED`.
- Validation collects every problem for a record (not just the first), so
  reports show the full set of issues.
- Shopify API failures parse `userErrors` into readable messages via
  `apps.shopify.exceptions.parse_user_errors`.
- The `ShopifyClient` retries 5xx, 429, and `THROTTLED` GraphQL errors with
  exponential backoff.

## Logging

Two layers:

- **Python `logging`** → console + rotating file at `data/logs/migration.log`
- **Database logs** → `MigrationLog` table, structured JSON `context`,
  browsable in the Django admin (inlined on the job detail page)

## Project structure

```
config/                  Django project (settings, urls, wsgi/asgi)
apps/
├── stores/              Store model + admin
├── migrations_core/     Models, services (job_runner, validator, checksum,
│                        logger, transformer), management commands
├── sources/             BaseSourceAdapter + CsvSourceAdapter + registry
├── shopify/             GraphQL client, mutations, importer classes
└── reports/             CSV report writers
data/
├── input/               Source CSVs (sample data committed)
├── output/              Generated per-job reports
└── logs/                Rotating log files
docs/
├── architecture.md
├── mapping_rules.md
└── migration_flow.md
```

## Roadmap

1. Enable real Shopify writes in `ProductImporter` (`productCreate` +
   `productVariantsBulkCreate` + `productCreateMedia`) and persist GIDs
   into `MigratedObject.target_gid`.
2. `retry_failed_migration` command that filters `status=FAILED` for a
   given job and re-runs only the loader.
3. `update` mode: load mapping, recompute checksum, skip unchanged rows,
   else call `productUpdate`.
4. Metafields and inventory level setting.
5. Additional source adapters (WooCommerce REST, custom REST, JSON,
   scraping output).

## Code style

- Black (line length 100)
- isort with `profile = "black"`
- PEP 8

```bash
black .
```
