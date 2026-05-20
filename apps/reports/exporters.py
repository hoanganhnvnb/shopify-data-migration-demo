"""CSV exporters for migration jobs.

Three reports are produced per job:

* ``validation_report.csv`` — every record processed, with status and error.
* ``migration_mapping.csv`` — source-id → Shopify GID for migrated records.
* ``failed_items.csv`` — only the FAILED rows, for retry triage.
"""

from __future__ import annotations

import csv
from pathlib import Path

from django.conf import settings

from apps.migrations_core.constants import ObjectStatus
from apps.migrations_core.models import MigratedObject


def _output_path(job_id: int, filename: str) -> Path:
    output_dir = Path(settings.DATA_OUTPUT_DIR) / f"job_{job_id}"
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir / filename


def write_validation_report(job_id: int) -> Path:
    path = _output_path(job_id, "validation_report.csv")
    qs = MigratedObject.objects.filter(job_id=job_id).order_by("source_id")
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            ["source_id", "handle", "status", "checksum", "error_message", "updated_at"]
        )
        for obj in qs:
            writer.writerow(
                [
                    obj.source_id,
                    obj.handle,
                    obj.status,
                    obj.checksum,
                    obj.error_message,
                    obj.updated_at.isoformat(),
                ]
            )
    return path


def write_mapping_report(job_id: int) -> Path:
    path = _output_path(job_id, "migration_mapping.csv")
    qs = MigratedObject.objects.filter(job_id=job_id, status=ObjectStatus.MIGRATED).order_by(
        "source_id"
    )
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            ["source_id", "entity_type", "handle", "target_gid", "checksum", "last_migrated_at"]
        )
        for obj in qs:
            writer.writerow(
                [
                    obj.source_id,
                    obj.entity_type,
                    obj.handle,
                    obj.target_gid,
                    obj.checksum,
                    obj.last_migrated_at.isoformat() if obj.last_migrated_at else "",
                ]
            )
    return path


def write_failed_items_report(job_id: int) -> Path:
    path = _output_path(job_id, "failed_items.csv")
    qs = MigratedObject.objects.filter(job_id=job_id, status=ObjectStatus.FAILED).order_by(
        "source_id"
    )
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["source_id", "handle", "error_message", "updated_at"])
        for obj in qs:
            writer.writerow(
                [
                    obj.source_id,
                    obj.handle,
                    obj.error_message,
                    obj.updated_at.isoformat(),
                ]
            )
    return path
