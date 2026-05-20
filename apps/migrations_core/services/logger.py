"""Job-scoped logger that writes both to Python logging and to the database.

Use :class:`JobLogger` from anywhere inside the migration pipeline that wants
its event to be auditable later through the Django admin. The database row
includes a structured ``context`` JSON field for filtering / reporting.
"""

from __future__ import annotations

import logging
from typing import Any

from apps.migrations_core.constants import LogLevel
from apps.migrations_core.models import MigratedObject, MigrationJob, MigrationLog

_py_logger = logging.getLogger("apps.migrations_core")


class JobLogger:
    """Persist structured events tied to a :class:`MigrationJob`."""

    def __init__(self, job: MigrationJob) -> None:
        self.job = job

    def log(
        self,
        level: str,
        message: str,
        *,
        migrated_object: MigratedObject | None = None,
        **context: Any,
    ) -> MigrationLog:
        # Always mirror the event to the standard Python logger so it lands in
        # the rotating log file too.
        _py_logger.log(_to_py_level(level), "job=%s %s %s", self.job.pk, message, context or "")
        return MigrationLog.objects.create(
            job=self.job,
            migrated_object=migrated_object,
            level=level,
            message=message,
            context=context or None,
        )

    def debug(self, message: str, **kw: Any) -> MigrationLog:
        return self.log(LogLevel.DEBUG, message, **kw)

    def info(self, message: str, **kw: Any) -> MigrationLog:
        return self.log(LogLevel.INFO, message, **kw)

    def warning(self, message: str, **kw: Any) -> MigrationLog:
        return self.log(LogLevel.WARNING, message, **kw)

    def error(self, message: str, **kw: Any) -> MigrationLog:
        return self.log(LogLevel.ERROR, message, **kw)


def _to_py_level(level: str) -> int:
    return {
        LogLevel.DEBUG: logging.DEBUG,
        LogLevel.INFO: logging.INFO,
        LogLevel.WARNING: logging.WARNING,
        LogLevel.ERROR: logging.ERROR,
    }.get(level, logging.INFO)
