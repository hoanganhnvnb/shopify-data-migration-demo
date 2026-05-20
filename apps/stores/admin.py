from django.contrib import admin

from .models import Store


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ("name", "domain", "api_version", "is_active", "updated_at")
    list_filter = ("is_active", "api_version")
    search_fields = ("name", "domain")
    readonly_fields = ("created_at", "updated_at")
