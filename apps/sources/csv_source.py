"""CSV source adapter.

Reads three CSV files (products, variants, images), joins them by
``source_id``, and yields :class:`StandardProduct` instances. Categories and
metafields are accepted as paths for forward compatibility but not consumed
in the MVP.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable, Iterator

from apps.migrations_core.constructs import (
    StandardImage,
    StandardOption,
    StandardProduct,
    StandardVariant,
)

from .base import BaseSourceAdapter
from .exceptions import SourceConfigError


def _split_tags(raw: str) -> list[str]:
    if not raw:
        return []
    return [t.strip() for t in raw.split("|") if t.strip()]


def _to_int(raw: str, default: int = 0) -> int:
    raw = (raw or "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        # Defer numeric validation to the validator; never crash the extract.
        return default


def _load_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise SourceConfigError(f"CSV file not found: {path}")
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _build_options(rows: Iterable[dict[str, str]]) -> list[StandardOption]:
    """Reconstruct the option set from variant rows.

    Variants may declare up to two options via columns ``option{N}_name`` and
    ``option{N}_value``. We preserve declaration order and de-duplicate values.
    """
    by_name: dict[str, list[str]] = {}
    for row in rows:
        for idx in (1, 2):
            name = (row.get(f"option{idx}_name") or "").strip()
            value = (row.get(f"option{idx}_value") or "").strip()
            if not name or not value:
                continue
            values = by_name.setdefault(name, [])
            if value not in values:
                values.append(value)
    return [StandardOption(name=name, values=values) for name, values in by_name.items()]


def _build_variants(rows: Iterable[dict[str, str]]) -> list[StandardVariant]:
    variants: list[StandardVariant] = []
    for row in rows:
        option_values: dict[str, str] = {}
        for idx in (1, 2):
            name = (row.get(f"option{idx}_name") or "").strip()
            value = (row.get(f"option{idx}_value") or "").strip()
            if name and value:
                option_values[name] = value
        compare = (row.get("compare_at_price") or "").strip() or None
        variants.append(
            StandardVariant(
                source_variant_id=(row.get("source_variant_id") or "").strip(),
                sku=(row.get("sku") or "").strip(),
                price=(row.get("price") or "").strip(),
                compare_at_price=compare,
                inventory_quantity=_to_int(row.get("inventory_quantity", "")),
                option_values=option_values,
            )
        )
    return variants


def _build_images(rows: Iterable[dict[str, str]]) -> list[StandardImage]:
    images: list[StandardImage] = []
    for row in rows:
        images.append(
            StandardImage(
                src=(row.get("src") or "").strip(),
                alt=(row.get("alt") or "").strip(),
                position=_to_int(row.get("position", ""), default=1),
            )
        )
    images.sort(key=lambda img: img.position)
    return images


class CsvSourceAdapter(BaseSourceAdapter):
    """Read products from a set of CSV files."""

    name = "csv"

    def __init__(
        self,
        products_path: str | Path,
        variants_path: str | Path,
        images_path: str | Path,
        categories_path: str | Path | None = None,
        metafields_path: str | Path | None = None,
    ) -> None:
        self.products_path = Path(products_path)
        self.variants_path = Path(variants_path)
        self.images_path = Path(images_path)
        self.categories_path = Path(categories_path) if categories_path else None
        self.metafields_path = Path(metafields_path) if metafields_path else None

    def iter_products(self) -> Iterator[StandardProduct]:
        product_rows = _load_csv(self.products_path)
        variant_rows = _load_csv(self.variants_path) if self.variants_path.exists() else []
        image_rows = _load_csv(self.images_path) if self.images_path.exists() else []

        variants_by_source: dict[str, list[dict[str, str]]] = {}
        for row in variant_rows:
            variants_by_source.setdefault(row.get("source_id", "").strip(), []).append(row)

        images_by_source: dict[str, list[dict[str, str]]] = {}
        for row in image_rows:
            images_by_source.setdefault(row.get("source_id", "").strip(), []).append(row)

        for row in product_rows:
            source_id = (row.get("source_id") or "").strip()
            related_variants = variants_by_source.get(source_id, [])
            related_images = images_by_source.get(source_id, [])
            yield StandardProduct(
                source_id=source_id,
                handle=(row.get("handle") or "").strip(),
                title=(row.get("title") or "").strip(),
                description_html=(row.get("description_html") or "").strip(),
                vendor=(row.get("vendor") or "").strip(),
                product_type=(row.get("product_type") or "").strip(),
                tags=_split_tags(row.get("tags", "")),
                status=(row.get("status") or "ACTIVE").strip().upper() or "ACTIVE",
                options=_build_options(related_variants),
                variants=_build_variants(related_variants),
                images=_build_images(related_images),
                metafields=[],
            )
