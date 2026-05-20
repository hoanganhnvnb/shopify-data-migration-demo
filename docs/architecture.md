# Architecture

## Layered design

```
+----------------------------------------------------------+
|  Management commands  (run_migration, export_..., retry) |
+----------------------------------------------------------+
|  Services             (JobRunner, Transformer, Validator,|
|                        Checksum, JobLogger)              |
+----------------------------------------------------------+
|  Adapters             (CsvSourceAdapter, ShopifyClient,  |
|                        ProductImporter, ...)             |
+----------------------------------------------------------+
|  Domain               (StandardProduct, StandardVariant, |
|                        StandardImage, StandardOption,    |
|                        StandardMetafield)                |
+----------------------------------------------------------+
|  Persistence          (Store, MigrationJob,              |
|                        MigratedObject, MigrationLog)     |
+----------------------------------------------------------+
```

Each layer only depends on the layers below it. Management commands compose
services, services orchestrate adapters and the domain, adapters speak to
the outside world (CSV, Shopify), and the domain is pure dataclasses with
no I/O.

## App responsibilities

| App | Type | Responsibility |
| --- | --- | --- |
| `apps.stores` | Django app | Store records (destination identity, never tokens) |
| `apps.migrations_core` | Django app | Models, services, management commands — the heart of the tool |
| `apps.sources` | Plain package | Source adapter interface + CSV implementation |
| `apps.shopify` | Plain package | GraphQL transport client, mutation strings, importer skeletons |
| `apps.reports` | Plain package | CSV exporters that read from the DB |

Only the two Django apps register models, so only they appear in
`INSTALLED_APPS`. The other three are pure service modules.

## Why flat, not nested

The original spec proposed `shopify_migration_tool/` as an outer folder
above `config/`, `apps/`, etc. We chose a flat layout because:

- the repo is single-project (no second Python package to disambiguate),
- it's the standard Django repo convention,
- one fewer directory level makes the file tree easier to read.

## Two-layer logging

| Layer | Where | What it captures |
| --- | --- | --- |
| Python `logging` | `data/logs/migration.log` (rotating) + console | Every event, including debug-level traces, library noise, retries |
| Database (`MigrationLog`) | SQLite | Only the events the pipeline explicitly records via `JobLogger` |

The DB layer stays small and auditable; the file layer stays detailed for
debugging. Both are populated from the same `JobLogger` call.

## Standard construct as dataclasses

The intermediate representation (`StandardProduct` and friends) is a small
set of dataclasses with `to_dict()` helpers. This gives:

- type-checkable shape (no silent dict-key typos),
- a single authoritative schema definition,
- a stable serialization for the checksum and snapshot fields.

The dict produced by `to_dict()` is the canonical wire format documented in
`docs/mapping_rules.md`.

## Idempotent mapping storage

`MigratedObject` has `unique_together = (store, entity_type, source_id)`.
The job runner uses `update_or_create`, so re-running on the same source
input upserts existing rows rather than producing duplicates. The
`checksum` field on each row will let post-MVP update mode detect whether
the source data actually changed since the last migration.

## Error containment

All per-item logic is wrapped in `try/except Exception` inside
`MigrationJobRunner._process_one`. A bad record produces a `FAILED`
`MigratedObject` row, a logged `MigrationLog` event, and the runner moves
on. The whole job only fails (status `FAILED`) if the outer loop raises —
e.g. the source file can't be opened at all.

## Shopify client boundary

`ShopifyClient` only knows about HTTP, retries, and top-level GraphQL
errors. It does **not** know what mutations exist or how to interpret
mutation-specific `userErrors`. That keeps the transport layer reusable
and forces the domain logic into the importer classes, where it belongs.
The `parse_user_errors(payload, key)` helper lets callers extract those
errors without re-implementing the same dict lookups.
