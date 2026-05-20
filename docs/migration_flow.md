# Migration flow

## Modes

### `dry_run` (MVP)

1. Resolve `Store` from `--store` argument.
2. Build the `MigrationJobRunner` and create a `MigrationJob` with status
   `RUNNING`.
3. For each product yielded by the source adapter:
   - Transform via `ProductTransformer` (no-op when adapter already
     yields `StandardProduct`).
   - Validate via `ProductValidator`; collect all errors.
   - Compute checksum, build snapshot.
   - **No Shopify call.** Upsert a `MigratedObject` row:
     - 0 errors → status `VALIDATED`
     - any errors → status `FAILED`, errors joined into
       `error_message`.
   - Log the outcome to `MigrationLog` and to the Python logger.
4. Set job counters (`total_items`, `success_count`, `failed_count`,
   `skipped_count`).
5. Final job status: `COMPLETED` if no failures, else
   `COMPLETED_WITH_ERRORS`.

### `import` (MVP skeleton)

Same as dry_run through validation. Valid records are then handed to
`ProductImporter.create_product`. In the MVP that raises
`NotImplementedError`, which the runner catches and records the record as
`SKIPPED` with the message returned by the importer. The skeleton lets
operators verify the full plumbing without touching the real Shopify API.

Post-MVP, the importer will:

1. `productCreate` mutation → returns Shopify GID.
2. `productVariantsBulkCreate` mutation → variants attached.
3. `productCreateMedia` mutation → images attached.
4. Persist `target_gid`, `last_migrated_at`, status `MIGRATED`.
5. Parse `userErrors` from each mutation; raise `ShopifyUserError` on
   failure; the runner records the row as `FAILED` with the readable
   user-error text.

### `retry_failed` (post-MVP)

`python manage.py retry_failed_migration --job-id <id>`

1. Load every `MigratedObject` for the job where `status=FAILED`.
2. Re-run only the loader for those records (skip validation if the source
   has not changed since — checked via checksum).
3. Update each row's status and counters on the original job (or open a
   new job linked to the failed-source records — design decision pending).

### `update` (post-MVP)

1. Iterate source records as in import mode.
2. For each record, look up its `MigratedObject` by
   `(store, entity_type, source_id)`.
3. If no row exists: route through normal import.
4. If row exists and checksum matches: status `SKIPPED`, no Shopify call.
5. If checksum differs: call `productUpdate` (and downstream variant/media
   updates as needed), refresh `checksum`, `raw_data_snapshot`, and
   `last_migrated_at`.

## Failure handling matrix

| Failure type | What happens to the record | What happens to the job |
| --- | --- | --- |
| Validation error | `MigratedObject.status=FAILED`, error in `error_message` | Continues; final status `COMPLETED_WITH_ERRORS` |
| Transform exception | Same as validation error, with `Transform failed` log | Continues |
| Shopify transport error (post-retry) | `status=FAILED`, error in `error_message` | Continues |
| Shopify userError | `status=FAILED` with parsed `userErrors` text | Continues |
| Unhandled runner exception | (none — row may be missing) | Job status `FAILED` |

## Idempotency

The runner uses `MigratedObject.objects.update_or_create` keyed by
`(store, entity_type, source_id)`. Re-running a job on the same input
refreshes the existing rows rather than producing duplicates.
