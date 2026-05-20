"""Orchestrates an end-to-end migration job.

The runner owns the ETL loop: extract via a source adapter, transform into the
standard construct, validate, persist a :class:`MigratedObject` per record,
and (in import mode) hand the record to the Shopify importer.

Per-item exceptions are caught so one bad record never aborts the run.
"""

from __future__ import annotations

import logging
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.migrations_core.constants import (
    EntityType,
    JobMode,
    JobStatus,
    ObjectStatus,
)
from apps.migrations_core.constructs import StandardProduct
from apps.migrations_core.models import MigratedObject, MigrationJob
from apps.sources.base import BaseSourceAdapter
from apps.stores.models import Store

from .checksum import compute_checksum
from .logger import JobLogger
from .transformer import ProductTransformer
from .validator import ProductValidator

_py_logger = logging.getLogger(__name__)


class JobOptions:
    """Lightweight container for CLI flags consumed by the runner."""

    def __init__(
        self,
        *,
        limit: int | None = None,
        skip_existing: bool = False,
    ) -> None:
        self.limit = limit
        self.skip_existing = skip_existing


class MigrationJobRunner:
    """Drive a single migration run from start to finish."""

    def __init__(
        self,
        *,
        store: Store,
        source: BaseSourceAdapter,
        mode: str,
        options: JobOptions | None = None,
    ) -> None:
        self.store = store
        self.source = source
        self.mode = mode
        self.options = options or JobOptions()
        self.transformer = ProductTransformer()
        self.validator = ProductValidator()

    def run(self) -> MigrationJob:
        job = MigrationJob.objects.create(
            store=self.store,
            source_type=self.source.name,
            mode=self.mode,
            status=JobStatus.RUNNING,
            started_at=timezone.now(),
        )
        log = JobLogger(job)
        log.info(
            "Job started",
            source=self.source.name,
            mode=self.mode,
            skip_existing=self.options.skip_existing,
            limit=self.options.limit,
        )

        total = success = failed = skipped = 0

        try:
            for product in self._iter_with_limit(self.source.iter_products()):
                total += 1
                outcome = self._process_one(job, log, product)
                if outcome == ObjectStatus.VALIDATED or outcome == ObjectStatus.MIGRATED:
                    success += 1
                elif outcome == ObjectStatus.FAILED:
                    failed += 1
                elif outcome == ObjectStatus.SKIPPED:
                    skipped += 1
        except Exception as exc:  # noqa: BLE001 - top-level safety net
            _py_logger.exception("Unhandled error in migration loop")
            log.error("Job aborted by unhandled exception", error=str(exc))
            job.status = JobStatus.FAILED
            job.total_items = total
            job.success_count = success
            job.failed_count = failed
            job.skipped_count = skipped
            job.finished_at = timezone.now()
            job.save()
            return job

        job.total_items = total
        job.success_count = success
        job.failed_count = failed
        job.skipped_count = skipped
        job.finished_at = timezone.now()
        job.status = JobStatus.COMPLETED_WITH_ERRORS if failed else JobStatus.COMPLETED
        job.save()
        log.info(
            "Job finished",
            status=job.status,
            total=total,
            success=success,
            failed=failed,
            skipped=skipped,
        )
        return job

    # --- internal helpers -------------------------------------------------

    def _iter_with_limit(self, iterator):
        if self.options.limit is None:
            yield from iterator
            return
        for i, item in enumerate(iterator):
            if i >= self.options.limit:
                return
            yield item

    def _process_one(self, job: MigrationJob, log: JobLogger, raw: Any) -> str:
        try:
            product = self.transformer.transform(raw)
        except Exception as exc:  # noqa: BLE001 - per-item safety
            source_id = getattr(raw, "source_id", "") or (
                raw.get("source_id", "") if isinstance(raw, dict) else ""
            )
            self._record_failure(job, log, source_id, "", "", str(exc), snapshot=None)
            return ObjectStatus.FAILED

        errors = self.validator.validate(product)
        snapshot = product.to_dict()
        checksum = compute_checksum(product)

        if errors:
            return self._record_validation_failure(job, log, product, errors, snapshot, checksum)

        if self.mode == JobMode.DRY_RUN:
            return self._record_validated(job, log, product, snapshot, checksum)

        if self.mode == JobMode.IMPORT:
            return self._run_import(job, log, product, snapshot, checksum)

        log.warning("Unsupported mode", mode=self.mode, source_id=product.source_id)
        return self._record_skipped(job, log, product, snapshot, checksum, "unsupported mode")

    @transaction.atomic
    def _record_validated(
        self,
        job: MigrationJob,
        log: JobLogger,
        product: StandardProduct,
        snapshot: dict[str, Any],
        checksum: str,
    ) -> str:
        obj = self._upsert_object(
            job=job,
            product=product,
            status=ObjectStatus.VALIDATED,
            checksum=checksum,
            snapshot=snapshot,
        )
        log.info(
            "Product validated",
            migrated_object=obj,
            source_id=product.source_id,
            handle=product.handle,
        )
        return ObjectStatus.VALIDATED

    @transaction.atomic
    def _record_validation_failure(
        self,
        job: MigrationJob,
        log: JobLogger,
        product: StandardProduct,
        errors: list,
        snapshot: dict[str, Any],
        checksum: str,
    ) -> str:
        message = "; ".join(str(e) for e in errors)
        obj = self._upsert_object(
            job=job,
            product=product,
            status=ObjectStatus.FAILED,
            checksum=checksum,
            snapshot=snapshot,
            error_message=message,
        )
        log.error(
            "Validation failed",
            migrated_object=obj,
            source_id=product.source_id,
            handle=product.handle,
            error_codes=[e.code for e in errors],
        )
        return ObjectStatus.FAILED

    @transaction.atomic
    def _record_skipped(
        self,
        job: MigrationJob,
        log: JobLogger,
        product: StandardProduct,
        snapshot: dict[str, Any],
        checksum: str,
        reason: str,
    ) -> str:
        obj = self._upsert_object(
            job=job,
            product=product,
            status=ObjectStatus.SKIPPED,
            checksum=checksum,
            snapshot=snapshot,
            error_message=reason,
        )
        log.warning(
            "Product skipped",
            migrated_object=obj,
            source_id=product.source_id,
            reason=reason,
        )
        return ObjectStatus.SKIPPED

    def _run_import(
        self,
        job: MigrationJob,
        log: JobLogger,
        product: StandardProduct,
        snapshot: dict[str, Any],
        checksum: str,
    ) -> str:
        # When the Shopify writer is not enabled the importer raises
        # NotImplementedError; surface that as SKIPPED so the run still
        # completes and the operator sees the reason for each item.
        from apps.shopify.product_importer import ProductImporter

        try:
            ProductImporter().create_product(product)
        except NotImplementedError as exc:
            return self._record_skipped(job, log, product, snapshot, checksum, str(exc))
        except Exception as exc:  # noqa: BLE001 - per-item safety
            obj = self._upsert_object(
                job=job,
                product=product,
                status=ObjectStatus.FAILED,
                checksum=checksum,
                snapshot=snapshot,
                error_message=f"Shopify import error: {exc}",
            )
            log.error(
                "Import failed",
                migrated_object=obj,
                source_id=product.source_id,
                error=str(exc),
            )
            return ObjectStatus.FAILED

        # Reached once the importer returns a GID.
        return ObjectStatus.MIGRATED

    def _record_failure(
        self,
        job: MigrationJob,
        log: JobLogger,
        source_id: str,
        handle: str,
        target_gid: str,
        error_message: str,
        snapshot: dict[str, Any] | None,
    ) -> None:
        try:
            obj, _ = MigratedObject.objects.update_or_create(
                store=self.store,
                entity_type=EntityType.PRODUCT,
                source_id=source_id or "(unknown)",
                defaults={
                    "job": job,
                    "handle": handle,
                    "target_gid": target_gid,
                    "status": ObjectStatus.FAILED,
                    "error_message": error_message,
                    "raw_data_snapshot": snapshot,
                },
            )
        except Exception:  # noqa: BLE001
            _py_logger.exception("Failed to record failure row for source_id=%s", source_id)
            return
        log.error(
            "Transform failed",
            migrated_object=obj,
            source_id=source_id,
            error=error_message,
        )

    def _upsert_object(
        self,
        *,
        job: MigrationJob,
        product: StandardProduct,
        status: str,
        checksum: str,
        snapshot: dict[str, Any],
        error_message: str = "",
    ) -> MigratedObject:
        defaults: dict[str, Any] = {
            "job": job,
            "handle": product.handle,
            "status": status,
            "checksum": checksum,
            "raw_data_snapshot": snapshot,
            "error_message": error_message,
        }
        if status == ObjectStatus.MIGRATED:
            defaults["last_migrated_at"] = timezone.now()
        obj, _ = MigratedObject.objects.update_or_create(
            store=self.store,
            entity_type=EntityType.PRODUCT,
            source_id=product.source_id,
            defaults=defaults,
        )
        return obj
