"""Shopify inventory importer."""

from __future__ import annotations

from apps.migrations_core.constructs import StandardVariant

from .client import ShopifyClient


class InventoryImporter:
    """Set inventory quantities at a Shopify location."""

    def __init__(self, client: ShopifyClient | None = None) -> None:
        self._client = client

    def set_inventory(self, location_id: str, variants: list[StandardVariant]) -> None:
        raise NotImplementedError(
            "Shopify inventory writes are not enabled in this build. "
            "Configure store credentials and enable the writer to use this path."
        )
