"""Migration-tracking models.

The database is the source of truth for migration state: every product/variant
record produced by the ETL pipeline is persisted as a :class:`MigratedObject`
so it can be queried, retried, exported, or used as the lookup table for the
post-MVP update mode.
"""

from __future__ import annotations

from django.db import models

from apps.stores.models import Store

from .constants import EntityType, JobMode, JobStatus, LogLevel, ObjectStatus


class MigrationJob(models.Model):
    """A single ETL run for a given store/source/mode."""

    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="jobs")
    source_type = models.CharField(max_length=32)
    mode = models.CharField(max_length=16, choices=JobMode.choices)
    status = models.CharField(max_length=24, choices=JobStatus.choices, default=JobStatus.PENDING)

    total_items = models.PositiveIntegerField(default=0)
    success_count = models.PositiveIntegerField(default=0)
    failed_count = models.PositiveIntegerField(default=0)
    skipped_count = models.PositiveIntegerField(default=0)

    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("status", "created_at"))]

    def __str__(self) -> str:
        return f"Job #{self.pk} [{self.mode}] {self.status}"


class MigratedObject(models.Model):
    """Source-to-target mapping for a single migrated record."""

    job = models.ForeignKey(MigrationJob, on_delete=models.CASCADE, related_name="items")
    store = models.ForeignKey(Store, on_delete=models.PROTECT, related_name="migrated_objects")
    entity_type = models.CharField(max_length=16, choices=EntityType.choices)

    source_id = models.CharField(max_length=255)
    source_variant_id = models.CharField(max_length=255, blank=True, default="")

    target_id = models.CharField(max_length=255, blank=True, default="")
    target_gid = models.CharField(max_length=255, blank=True, default="")
    handle = models.CharField(max_length=255, blank=True, default="")

    status = models.CharField(
        max_length=16, choices=ObjectStatus.choices, default=ObjectStatus.PENDING
    )
    checksum = models.CharField(max_length=64, blank=True, default="")
    error_message = models.TextField(blank=True, default="")
    raw_data_snapshot = models.JSONField(blank=True, null=True)

    last_migrated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-updated_at",)
        # One mapping row per (store, entity_type, source_id) keeps update mode idempotent.
        unique_together = (("store", "entity_type", "source_id"),)
        indexes = [
            models.Index(fields=("job", "status")),
            models.Index(fields=("store", "source_id")),
        ]

    def __str__(self) -> str:
        return f"{self.entity_type}:{self.source_id} -> {self.target_gid or '-'} [{self.status}]"


class MigrationLog(models.Model):
    """Structured per-event log row tied to a job (and optionally an object)."""

    job = models.ForeignKey(MigrationJob, on_delete=models.CASCADE, related_name="logs")
    migrated_object = models.ForeignKey(
        MigratedObject,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="logs",
    )
    level = models.CharField(max_length=8, choices=LogLevel.choices, default=LogLevel.INFO)
    message = models.TextField()
    context = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("job", "level"))]

    def __str__(self) -> str:
        return f"[{self.level}] job={self.job_id} {self.message[:60]}"
