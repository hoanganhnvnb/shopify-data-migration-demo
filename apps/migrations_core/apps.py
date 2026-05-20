from django.apps import AppConfig


class MigrationsCoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.migrations_core"
    label = "migrations_core"
    verbose_name = "Migrations Core"
