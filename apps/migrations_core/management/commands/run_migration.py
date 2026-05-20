"""Run a migration job from the command line.

Examples::

    python manage.py run_migration --store demo --source csv --dry-run
    python manage.py run_migration --store demo --source csv --import
"""

from __future__ import annotations

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.migrations_core.constants import JobMode
from apps.migrations_core.services.job_runner import JobOptions, MigrationJobRunner
from apps.sources.exceptions import SourceError
from apps.sources.registry import get_adapter
from apps.stores.models import Store


class Command(BaseCommand):
    help = "Run an ETL migration job into a Shopify store."

    def add_arguments(self, parser) -> None:
        parser.add_argument("--store", required=True, help="Store name (created on demand).")
        parser.add_argument(
            "--source",
            default=settings.SOURCE_TYPE,
            help=f"Source adapter to use (default: {settings.SOURCE_TYPE}).",
        )
        mode_group = parser.add_mutually_exclusive_group()
        mode_group.add_argument(
            "--dry-run", action="store_true", help="Validate without writing to Shopify."
        )
        mode_group.add_argument(
            "--import",
            dest="do_import",
            action="store_true",
            help="Import valid records to Shopify.",
        )
        mode_group.add_argument(
            "--update", action="store_true", help="Update existing records using stored mapping."
        )
        parser.add_argument("--limit", type=int, default=None, help="Process at most N records.")
        parser.add_argument(
            "--skip-existing",
            action="store_true",
            help="Skip products that already have a successful mapping for this store.",
        )

    def handle(self, *args, **options) -> None:
        mode = self._resolve_mode(options)
        store = self._resolve_store(options["store"])
        try:
            source = get_adapter(options["source"])
        except SourceError as exc:
            raise CommandError(str(exc)) from exc

        runner = MigrationJobRunner(
            store=store,
            source=source,
            mode=mode,
            options=JobOptions(
                limit=options.get("limit"),
                skip_existing=options.get("skip_existing", False),
            ),
        )
        job = runner.run()
        self._print_summary(job)

    def _resolve_mode(self, options: dict) -> str:
        if options.get("dry_run"):
            return JobMode.DRY_RUN
        if options.get("do_import"):
            return JobMode.IMPORT
        if options.get("update"):
            return JobMode.UPDATE
        # Default to dry-run when no mode flag is passed; safer than calling Shopify by accident.
        return JobMode.DRY_RUN

    def _resolve_store(self, name: str):
        store, created = Store.objects.get_or_create(
            name=name,
            defaults={
                "domain": settings.SHOPIFY_STORE_DOMAIN or f"{name}.example.com",
                "api_version": settings.SHOPIFY_API_VERSION,
            },
        )
        if created:
            self.stdout.write(self.style.NOTICE(f"Created store record: {store}"))
        return store

    def _print_summary(self, job) -> None:
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Job #{job.pk} {job.status}"))
        self.stdout.write(f"  store        : {job.store}")
        self.stdout.write(f"  mode         : {job.mode}")
        self.stdout.write(f"  source       : {job.source_type}")
        self.stdout.write(f"  total        : {job.total_items}")
        self.stdout.write(f"  validated    : {job.success_count}")
        self.stdout.write(f"  failed       : {job.failed_count}")
        self.stdout.write(f"  skipped      : {job.skipped_count}")
        self.stdout.write(f"  started_at   : {job.started_at}")
        self.stdout.write(f"  finished_at  : {job.finished_at}")
