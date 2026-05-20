"""Source-agnostic, Shopify-agnostic intermediate constructs.

Every source adapter normalizes into these dataclasses, and downstream
validators / loaders only ever read this shape. Switching source format or
destination platform should not require touching these definitions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class StandardOption:
    name: str
    values: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {"name": self.name, "values": list(self.values)}


@dataclass
class StandardVariant:
    source_variant_id: str
    sku: str = ""
    # ``price`` is what the customer pays. ``compare_at_price`` is the
    # strike-through "was" price (set only when the variant is on sale).
    price: str = "0.00"
    compare_at_price: str | None = None
    inventory_quantity: int = 0
    option_values: dict[str, str] = field(default_factory=dict)
    image_url: str = ""
    weight: float | None = None
    barcode: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_variant_id": self.source_variant_id,
            "sku": self.sku,
            "price": self.price,
            "compare_at_price": self.compare_at_price,
            "inventory_quantity": self.inventory_quantity,
            "option_values": dict(self.option_values),
            "image_url": self.image_url,
            "weight": self.weight,
            "barcode": self.barcode,
        }


@dataclass
class StandardImage:
    src: str
    alt: str = ""
    position: int = 1

    def to_dict(self) -> dict[str, Any]:
        return {"src": self.src, "alt": self.alt, "position": self.position}


@dataclass
class StandardMetafield:
    namespace: str
    key: str
    type: str
    value: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "namespace": self.namespace,
            "key": self.key,
            "type": self.type,
            "value": self.value,
        }


@dataclass
class StandardProduct:
    source_id: str
    handle: str
    title: str
    description_html: str = ""
    vendor: str = ""
    product_type: str = ""
    tags: list[str] = field(default_factory=list)
    status: str = "ACTIVE"
    options: list[StandardOption] = field(default_factory=list)
    variants: list[StandardVariant] = field(default_factory=list)
    images: list[StandardImage] = field(default_factory=list)
    metafields: list[StandardMetafield] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "handle": self.handle,
            "title": self.title,
            "description_html": self.description_html,
            "vendor": self.vendor,
            "product_type": self.product_type,
            "tags": list(self.tags),
            "status": self.status,
            "options": [o.to_dict() for o in self.options],
            "variants": [v.to_dict() for v in self.variants],
            "images": [i.to_dict() for i in self.images],
            "metafields": [m.to_dict() for m in self.metafields],
        }
