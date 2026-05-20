"""Transform raw source data into the standard product construct.

The CSV adapter already yields :class:`StandardProduct` instances, so the
transformer is currently a thin pass-through. It exists as the stable hook
for future source adapters (REST, JSON, scrapers) that return raw dicts and
need normalization before validation.
"""

from __future__ import annotations

from typing import Any

from apps.migrations_core.constructs import StandardProduct


class ProductTransformer:
    """Normalize raw source records into ``StandardProduct``."""

    def transform(self, raw: Any) -> StandardProduct:
        if isinstance(raw, StandardProduct):
            return raw
        if isinstance(raw, dict):
            # Future adapters can yield dicts in the canonical shape.
            return self._from_dict(raw)
        raise TypeError(
            f"ProductTransformer cannot transform {type(raw).__name__}; "
            "expected StandardProduct or dict."
        )

    def _from_dict(self, raw: dict[str, Any]) -> StandardProduct:
        from apps.migrations_core.constructs import (
            StandardImage,
            StandardMetafield,
            StandardOption,
            StandardVariant,
        )

        return StandardProduct(
            source_id=str(raw.get("source_id", "")),
            handle=str(raw.get("handle", "")),
            title=str(raw.get("title", "")),
            description_html=str(raw.get("description_html", "")),
            vendor=str(raw.get("vendor", "")),
            product_type=str(raw.get("product_type", "")),
            tags=list(raw.get("tags", [])),
            status=str(raw.get("status", "ACTIVE")),
            options=[StandardOption(**o) for o in raw.get("options", [])],
            variants=[StandardVariant(**v) for v in raw.get("variants", [])],
            images=[StandardImage(**i) for i in raw.get("images", [])],
            metafields=[StandardMetafield(**m) for m in raw.get("metafields", [])],
        )
