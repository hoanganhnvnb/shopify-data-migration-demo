from __future__ import annotations

from django.contrib import admin, messages
from django.utils.html import format_html
from django.utils.timesince import timesince

from apps.reports.exporters import (
    write_failed_items_report,
    write_mapping_report,
    write_validation_report,
)

from .models import MigratedObject, MigrationJob, MigrationLog


class MigratedObjectInline(admin.TabularInline):
    """Items processed by a job, displayed inline on the job detail page."""

    model = MigratedObject
    extra = 0
    can_delete = False
    show_change_link = True
    fields = ("entity_type", "source_id", "handle", "status", "short_error", "target_gid")
    readonly_fields = fields
    ordering = ("source_id",)

    @admin.display(description="Error")
    def short_error(self, obj: MigratedObject) -> str:
        if not obj.error_message:
            return ""
        return (obj.error_message[:80] + "…") if len(obj.error_message) > 80 else obj.error_message

    def has_add_permission(self, request, obj=None) -> bool:
        return False


class MigrationLogInline(admin.TabularInline):
    """Job-level log entries, inline."""

    model = MigrationLog
    extra = 0
    can_delete = False
    fields = ("created_at", "level", "short_message", "context")
    readonly_fields = fields
    ordering = ("-created_at",)
    max_num = 50  # avoid loading thousands of rows on the detail page

    @admin.display(description="Message")
    def short_message(self, obj: MigrationLog) -> str:
        return (obj.message[:120] + "…") if len(obj.message) > 120 else obj.message

    def has_add_permission(self, request, obj=None) -> bool:
        return False


@admin.register(MigrationJob)
class MigrationJobAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "store",
        "mode",
        "colored_status",
        "progress",
        "success_count",
        "failed_count",
        "skipped_count",
        "duration",
        "finished_at",
    )
    list_filter = ("status", "mode", "source_type", "store")
    search_fields = ("id", "store__domain", "store__name")
    readonly_fields = (
        "store",
        "source_type",
        "mode",
        "status",
        "total_items",
        "success_count",
        "failed_count",
        "skipped_count",
        "started_at",
        "finished_at",
        "created_at",
        "updated_at",
    )
    inlines = (MigratedObjectInline, MigrationLogInline)
    actions = ("export_reports_action",)

    # --- computed columns -------------------------------------------------

    @admin.display(description="Progress", ordering="total_items")
    def progress(self, obj: MigrationJob) -> str:
        if not obj.total_items:
            return "—"
        done = obj.success_count + obj.failed_count + obj.skipped_count
        pct = round(done / obj.total_items * 100)
        return format_html(
            '<div style="background:#eee;width:90px;border-radius:3px;overflow:hidden;">'
            '<div style="background:#4caf50;width:{}px;color:white;text-align:center;'
            'font-size:11px;line-height:14px;">{}%</div></div>'
            "<small>{}/{}</small>",
            int(pct * 0.9),
            pct,
            done,
            obj.total_items,
        )

    @admin.display(description="Status")
    def colored_status(self, obj: MigrationJob) -> str:
        palette = {
            "PENDING": "#999",
            "RUNNING": "#2196f3",
            "COMPLETED": "#4caf50",
            "COMPLETED_WITH_ERRORS": "#ff9800",
            "FAILED": "#f44336",
        }
        color = palette.get(obj.status, "#666")
        return format_html(
            '<span style="color:white;background:{};padding:2px 6px;border-radius:3px;'
            'font-size:11px;">{}</span>',
            color,
            obj.status,
        )

    @admin.display(description="Duration")
    def duration(self, obj: MigrationJob) -> str:
        if not obj.started_at:
            return "—"
        if not obj.finished_at:
            return f"running ({timesince(obj.started_at)})"
        delta = obj.finished_at - obj.started_at
        seconds = delta.total_seconds()
        if seconds < 1:
            return f"{int(seconds * 1000)} ms"
        if seconds < 60:
            return f"{seconds:.2f} s"
        return f"{seconds / 60:.1f} min"

    # --- actions ----------------------------------------------------------

    @admin.action(description="Export CSV reports for selected job(s)")
    def export_reports_action(self, request, queryset) -> None:
        paths: list[str] = []
        for job in queryset:
            paths.append(str(write_validation_report(job.pk)))
            paths.append(str(write_mapping_report(job.pk)))
            paths.append(str(write_failed_items_report(job.pk)))
        self.message_user(
            request,
            f"Wrote {len(paths)} report file(s): " + "; ".join(paths),
            level=messages.SUCCESS,
        )


@admin.register(MigratedObject)
class MigratedObjectAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "job",
        "entity_type",
        "source_id",
        "handle",
        "colored_status",
        "target_gid",
        "short_error",
        "updated_at",
    )
    list_filter = ("status", "entity_type", "store", "job")
    search_fields = ("source_id", "handle", "target_gid", "error_message")
    readonly_fields = (
        "job",
        "store",
        "entity_type",
        "source_id",
        "source_variant_id",
        "target_id",
        "target_gid",
        "handle",
        "status",
        "checksum",
        "error_message",
        "raw_data_snapshot",
        "last_migrated_at",
        "created_at",
        "updated_at",
    )

    @admin.display(description="Status")
    def colored_status(self, obj: MigratedObject) -> str:
        palette = {
            "PENDING": "#999",
            "VALIDATED": "#2196f3",
            "MIGRATED": "#4caf50",
            "FAILED": "#f44336",
            "SKIPPED": "#ff9800",
        }
        color = palette.get(obj.status, "#666")
        return format_html(
            '<span style="color:white;background:{};padding:2px 6px;border-radius:3px;'
            'font-size:11px;">{}</span>',
            color,
            obj.status,
        )

    @admin.display(description="Error")
    def short_error(self, obj: MigratedObject) -> str:
        if not obj.error_message:
            return ""
        return (obj.error_message[:80] + "…") if len(obj.error_message) > 80 else obj.error_message


@admin.register(MigrationLog)
class MigrationLogAdmin(admin.ModelAdmin):
    list_display = ("id", "job", "level", "short_message", "created_at")
    list_filter = ("level", "job")
    search_fields = ("message",)
    readonly_fields = ("job", "migrated_object", "level", "message", "context", "created_at")

    @admin.display(description="Message")
    def short_message(self, obj: MigrationLog) -> str:
        return (obj.message[:120] + "…") if len(obj.message) > 120 else obj.message
