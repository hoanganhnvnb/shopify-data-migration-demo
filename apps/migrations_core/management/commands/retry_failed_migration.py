"""Retry the failed items from a previous migration job."""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Retry failed items from a previous job."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--job-id", type=int, required=True)
        parser.add_argument("--limit", type=int, default=None)

    def handle(self, *args, **options) -> None:
        raise CommandError(
            "retry_failed_migration is on the roadmap and is not enabled in this build."
        )
