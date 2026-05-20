"""Shopify inventory importer (skeleton). Real implementation is post-MVP."""

from __future__ import annotations

from apps.migrations_core.constructs import StandardVariant

from .client import ShopifyClient


class InventoryImporter:
    """Set inventory quantities at a Shopify location."""

    def __init__(self, client: ShopifyClient | None = None) -> None:
        self._client = client

    def set_inventory(self, location_id: str, variants: list[StandardVariant]) -> None:
        raise NotImplementedError(
            "Inventory setting lands in post-MVP step; run with --dry-run for the MVP."
        )
