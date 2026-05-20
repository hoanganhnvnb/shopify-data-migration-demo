"""Source adapter registry."""

from __future__ import annotations

from django.conf import settings

from .base import BaseSourceAdapter
from .csv_source import CsvSourceAdapter
from .exceptions import SourceConfigError


def get_adapter(source_type: str) -> BaseSourceAdapter:
    """Return a configured source adapter for ``source_type``.

    The configuration (file paths, credentials) is read from Django settings
    so callers don't have to thread env variables around.
    """
    source_type = source_type.lower().strip()
    if source_type == CsvSourceAdapter.name:
        return CsvSourceAdapter(
            products_path=settings.SOURCE_PRODUCTS_FILE,
            variants_path=settings.SOURCE_VARIANTS_FILE,
            images_path=settings.SOURCE_IMAGES_FILE,
            categories_path=settings.SOURCE_CATEGORIES_FILE,
            metafields_path=settings.SOURCE_METAFIELDS_FILE,
        )
    raise SourceConfigError(f"Unknown source type: {source_type!r}")
