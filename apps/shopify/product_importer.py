"""Shopify product importer.

Wires the call path from a :class:`StandardProduct` through
``productCreate`` / ``productVariantsBulkCreate`` / ``productCreateMedia``.
Actual mutation execution is disabled until a live store credential is
configured.
"""

from __future__ import annotations

from apps.migrations_core.constructs import StandardProduct

from .client import ShopifyClient


class ProductImporter:
    """Create a product in Shopify from a :class:`StandardProduct`."""

    def __init__(self, client: ShopifyClient | None = None) -> None:
        self._client = client

    def create_product(self, product: StandardProduct) -> dict:
        """Create the product and return ``{id, gid, handle}``.

        Steps:

        1. Run ``productCreate`` with title / description / options.
        2. Run ``productVariantsBulkCreate`` to attach variants.
        3. Run ``productCreateMedia`` to attach images.
        4. Parse ``userErrors`` from each mutation and raise
           :class:`ShopifyUserError` on failure.
        """
        raise NotImplementedError(
            "Shopify product writes are not enabled in this build. "
            "Run with --dry-run, or configure store credentials and enable the writer."
        )
