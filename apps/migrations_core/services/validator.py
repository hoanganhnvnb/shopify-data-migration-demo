"""Pre-load validation for the standard product construct.

The validator collects all problems for a given product and returns them
rather than raising on the first error. The job runner decides what to do
with the returned list (typically: mark FAILED, log each, continue).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse

from apps.migrations_core.constructs import StandardProduct


@dataclass
class ValidationError:
    code: str
    field: str
    message: str

    def __str__(self) -> str:
        return f"[{self.code}] {self.field}: {self.message}"


class ProductValidator:
    """Run the 9 validation rules against a :class:`StandardProduct`.

    ``seen_handles`` and ``seen_skus`` carry across calls inside a single
    job so duplicate detection works at the batch level.
    """

    def __init__(self) -> None:
        self.seen_handles: set[str] = set()
        self.seen_skus: set[str] = set()

    def validate(self, product: StandardProduct) -> list[ValidationError]:
        errors: list[ValidationError] = []
        errors += self._check_source_id(product)
        errors += self._check_title(product)
        errors += self._check_handle(product)
        errors += self._check_options(product)
        errors += self._check_variants(product)
        errors += self._check_images(product)

        # Only register the handle once the row has otherwise been seen, so a
        # second product with the same handle is the one flagged as duplicate.
        if product.handle:
            self.seen_handles.add(product.handle)
        return errors

    def _check_source_id(self, product: StandardProduct) -> list[ValidationError]:
        if not product.source_id:
            return [ValidationError("MISSING_SOURCE_ID", "source_id", "source_id is required")]
        return []

    def _check_title(self, product: StandardProduct) -> list[ValidationError]:
        if not product.title.strip():
            return [ValidationError("MISSING_TITLE", "title", "title is required")]
        return []

    def _check_handle(self, product: StandardProduct) -> list[ValidationError]:
        if not product.handle:
            return [ValidationError("MISSING_HANDLE", "handle", "handle is required")]
        if product.handle in self.seen_handles:
            return [
                ValidationError(
                    "DUPLICATE_HANDLE",
                    "handle",
                    f"handle {product.handle!r} already seen in this job",
                )
            ]
        return []

    def _check_options(self, product: StandardProduct) -> list[ValidationError]:
        errors: list[ValidationError] = []
        for option in product.options:
            if not option.name:
                errors.append(ValidationError("INVALID_OPTION", "options", "option name is empty"))
            if not option.values:
                errors.append(
                    ValidationError(
                        "INVALID_OPTION",
                        "options",
                        f"option {option.name!r} has no values",
                    )
                )
        return errors

    def _check_variants(self, product: StandardProduct) -> list[ValidationError]:
        errors: list[ValidationError] = []
        if not product.variants:
            errors.append(
                ValidationError("MISSING_VARIANTS", "variants", "at least one variant required")
            )
            return errors

        option_names = {o.name for o in product.options}
        for variant in product.variants:
            if not variant.sku:
                errors.append(
                    ValidationError(
                        "MISSING_SKU",
                        "variants.sku",
                        f"variant {variant.source_variant_id!r} has no SKU",
                    )
                )
            elif variant.sku in self.seen_skus:
                errors.append(
                    ValidationError(
                        "DUPLICATE_SKU",
                        "variants.sku",
                        f"SKU {variant.sku!r} already seen in this job",
                    )
                )
            else:
                self.seen_skus.add(variant.sku)

            errors += self._check_price(variant.source_variant_id, variant.price)
            errors += self._check_sale_price(
                variant.source_variant_id, variant.price, variant.compare_at_price
            )

            # Variant must declare a value for every product-level option.
            for option_name in option_names:
                if option_name not in variant.option_values:
                    errors.append(
                        ValidationError(
                            "MISSING_OPTION_VALUE",
                            "variants.option_values",
                            f"variant {variant.source_variant_id!r} missing value for option "
                            f"{option_name!r}",
                        )
                    )
        return errors

    def _check_price(self, variant_id: str, price: str) -> list[ValidationError]:
        if price is None or price == "":
            return [
                ValidationError(
                    "INVALID_PRICE",
                    "variants.price",
                    f"variant {variant_id!r} has empty price",
                )
            ]
        try:
            value = Decimal(price)
        except InvalidOperation:
            return [
                ValidationError(
                    "INVALID_PRICE",
                    "variants.price",
                    f"variant {variant_id!r} has non-numeric price {price!r}",
                )
            ]
        if value < 0:
            return [
                ValidationError(
                    "INVALID_PRICE",
                    "variants.price",
                    f"variant {variant_id!r} has negative price",
                )
            ]
        return []

    def _check_sale_price(
        self, variant_id: str, price: str, compare_at_price: str | None
    ) -> list[ValidationError]:
        # ``compare_at_price`` is Shopify's strike-through "was" price; it must
        # be strictly greater than the current ``price`` when present.
        if compare_at_price in (None, ""):
            return []
        try:
            cap = Decimal(compare_at_price)
            current = Decimal(price)
        except InvalidOperation:
            # The price rule already reports non-numeric ``price``; no need to
            # duplicate the noise here.
            return []
        if cap <= current:
            return [
                ValidationError(
                    "INVALID_SALE_PRICE",
                    "variants.sale_price",
                    f"variant {variant_id!r}: sale_price ({current}) must be lower than "
                    f"regular price ({cap})",
                )
            ]
        return []

    def _check_images(self, product: StandardProduct) -> list[ValidationError]:
        errors: list[ValidationError] = []
        for image in product.images:
            parsed = urlparse(image.src)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                errors.append(
                    ValidationError(
                        "INVALID_IMAGE_URL",
                        "images.src",
                        f"image src {image.src!r} is not a valid http(s) URL",
                    )
                )
        return errors
