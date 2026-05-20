"""Export per-job CSV reports to ``data/output/job_<id>/``."""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from apps.migrations_core.models import MigrationJob
from apps.reports.exporters import (
    write_failed_items_report,
    write_mapping_report,
    write_validation_report,
)


class Command(BaseCommand):
    help = "Export validation, mapping, and failed-items CSV reports for a migration job."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--job-id", type=int, required=True)

    def handle(self, *args, **options) -> None:
        job_id = options["job_id"]
        if not MigrationJob.objects.filter(pk=job_id).exists():
            raise CommandError(f"MigrationJob #{job_id} does not exist.")

        validation_path = write_validation_report(job_id)
        mapping_path = write_mapping_report(job_id)
        failed_path = write_failed_items_report(job_id)

        self.stdout.write(self.style.SUCCESS(f"Reports written for job #{job_id}:"))
        self.stdout.write(f"  validation : {validation_path}")
        self.stdout.write(f"  mapping    : {mapping_path}")
        self.stdout.write(f"  failed     : {failed_path}")
