"""Retry the failed items from a previous migration job.

Implemented post-MVP. The skeleton lives here so the command surface is
already discoverable via ``python manage.py help``.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Retry failed items from a previous job (post-MVP)."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--job-id", type=int, required=True)
        parser.add_argument("--limit", type=int, default=None)

    def handle(self, *args, **options) -> None:
        raise CommandError(
            "retry_failed_migration is part of the post-MVP roadmap "
            "and has not been implemented yet."
        )
