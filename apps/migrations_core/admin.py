from django.contrib import admin

from .models import MigratedObject, MigrationJob, MigrationLog


@admin.register(MigrationJob)
class MigrationJobAdmin(admin.ModelAdmin):
    list_display = (
        "id",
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
    )
    list_filter = ("status", "mode", "source_type", "store")
    search_fields = ("id", "store__domain")
    readonly_fields = ("created_at", "updated_at", "started_at", "finished_at")


@admin.register(MigratedObject)
class MigratedObjectAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "job",
        "entity_type",
        "source_id",
        "handle",
        "target_gid",
        "status",
        "last_migrated_at",
    )
    list_filter = ("status", "entity_type", "store")
    search_fields = ("source_id", "handle", "target_gid")
    readonly_fields = ("created_at", "updated_at", "last_migrated_at", "raw_data_snapshot")


@admin.register(MigrationLog)
class MigrationLogAdmin(admin.ModelAdmin):
    list_display = ("id", "job", "level", "message_preview", "created_at")
    list_filter = ("level",)
    search_fields = ("message",)
    readonly_fields = ("created_at", "context")

    @admin.display(description="Message")
    def message_preview(self, obj: MigrationLog) -> str:
        return obj.message[:80]
