"""Shopify media importer (skeleton). Real implementation is post-MVP."""

from __future__ import annotations

from apps.migrations_core.constructs import StandardImage

from .client import ShopifyClient


class MediaImporter:
    """Attach product images to an existing Shopify product."""

    def __init__(self, client: ShopifyClient | None = None) -> None:
        self._client = client

    def attach_media(self, product_gid: str, images: list[StandardImage]) -> list[dict]:
        raise NotImplementedError(
            "Media import lands in post-MVP step; run with --dry-run for the MVP."
        )
