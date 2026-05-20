"""Shopify media importer."""

from __future__ import annotations

from apps.migrations_core.constructs import StandardImage

from .client import ShopifyClient


class MediaImporter:
    """Attach product images to an existing Shopify product."""

    def __init__(self, client: ShopifyClient | None = None) -> None:
        self._client = client

    def attach_media(self, product_gid: str, images: list[StandardImage]) -> list[dict]:
        raise NotImplementedError(
            "Shopify media writes are not enabled in this build. "
            "Configure store credentials and enable the writer to use this path."
        )
