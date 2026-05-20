"""Shopify product importer (skeleton).

The MVP only validates and persists mappings; real product creation lands in
the post-MVP roadmap. The skeleton makes the call surface explicit and lets
the job runner exercise the import code path safely.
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

        Post-MVP this will:
        1. Run ``productCreate`` with title/description/options.
        2. Run ``productVariantsBulkCreate`` to attach variants.
        3. Run ``productCreateMedia`` to attach images.
        4. Parse ``userErrors`` from each mutation and raise
           :class:`ShopifyUserError` on failure.
        """
        raise NotImplementedError(
            "Real Shopify product creation lands in post-MVP step. "
            "Run with --dry-run for the MVP."
        )
