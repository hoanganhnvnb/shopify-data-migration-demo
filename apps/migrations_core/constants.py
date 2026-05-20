"""Enumerated values used across the migration domain."""

from __future__ import annotations

from django.db import models


class JobMode(models.TextChoices):
    DRY_RUN = "dry_run", "Dry run"
    IMPORT = "import", "Import"
    RETRY_FAILED = "retry_failed", "Retry failed"
    UPDATE = "update", "Update"


class JobStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    RUNNING = "RUNNING", "Running"
    COMPLETED = "COMPLETED", "Completed"
    COMPLETED_WITH_ERRORS = "COMPLETED_WITH_ERRORS", "Completed with errors"
    FAILED = "FAILED", "Failed"


class EntityType(models.TextChoices):
    PRODUCT = "product", "Product"
    VARIANT = "variant", "Variant"
    IMAGE = "image", "Image"
    METAFIELD = "metafield", "Metafield"
    INVENTORY = "inventory", "Inventory"


class ObjectStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    VALIDATED = "VALIDATED", "Validated"
    MIGRATED = "MIGRATED", "Migrated"
    FAILED = "FAILED", "Failed"
    SKIPPED = "SKIPPED", "Skipped"


class LogLevel(models.TextChoices):
    DEBUG = "DEBUG", "Debug"
    INFO = "INFO", "Info"
    WARNING = "WARNING", "Warning"
    ERROR = "ERROR", "Error"


SOURCE_TYPE_CSV = "csv"
