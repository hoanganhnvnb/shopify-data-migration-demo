# Mapping rules

## The standard product construct

Every source adapter must produce this shape (defined as dataclasses in
`apps/migrations_core/constructs.py`):

```jsonc
{
  "source_id": "P-1001",                // required, unique within the source
  "handle": "classic-t-shirt",          // required, becomes the Shopify handle
  "title": "Classic T-Shirt",           // required
  "description_html": "<p>...</p>",     // optional, raw HTML
  "vendor": "Demo Brand",
  "product_type": "T-Shirt",
  "tags": ["summer", "cotton"],
  "status": "ACTIVE",                   // ACTIVE | DRAFT | ARCHIVED
  "options": [
    {"name": "Size", "values": ["S", "M", "L"]},
    {"name": "Color", "values": ["Black", "White"]}
  ],
  "variants": [
    {
      "source_variant_id": "V-1001-S-BLK",
      "sku": "TS-BLK-S",
      "price": "19.99",                 // string, two decimals expected
      "compare_at_price": "29.99",      // nullable
      "inventory_quantity": 20,
      "option_values": {"Size": "S", "Color": "Black"}
    }
  ],
  "images": [
    {"src": "https://...", "alt": "Front", "position": 1}
  ],
  "metafields": [
    {"namespace": "custom", "key": "material", "type": "single_line_text_field", "value": "cotton"}
  ]
}
```

## CSV → standard mapping

### `products.csv`

| Column | Standard field | Notes |
| --- | --- | --- |
| `source_id` | `source_id` | Required |
| `handle` | `handle` | Required, must be unique within a job |
| `title` | `title` | Required |
| `description_html` | `description_html` | Raw HTML, passed through |
| `vendor` | `vendor` | |
| `product_type` | `product_type` | |
| `tags` | `tags` | Split on `\|` |
| `status` | `status` | Upper-cased; default `ACTIVE` |
| `image_url` | (cover image) | Used as cover; also used as the only image when `images.csv` has no rows for this product. Also used as the per-variant fallback when a variant row has no `image_url` |
| `price` | (default regular price) | Fallback when a variant row leaves `price` empty |
| `sale_price` | (default sale price) | Fallback when a variant row leaves `sale_price` empty |

### `variants.csv`

| Column | Standard field | Notes |
| --- | --- | --- |
| `source_id` | (join key) | Links variant to product |
| `source_variant_id` | `variant.source_variant_id` | |
| `sku` | `variant.sku` | Required for valid records |
| `price` | `variant.price` / `variant.compare_at_price` | Regular price; see sale rules below |
| `sale_price` | `variant.price` / `variant.compare_at_price` | Discounted price; see sale rules below |
| `inventory_quantity` | `variant.inventory_quantity` | Coerced to int; non-numeric → 0 (validator may flag) |
| `option1_name` / `option1_value` | `option_values[name] = value` | Same for option2 |
| `option2_name` / `option2_value` | `option_values[name] = value` | |
| `image_url` | `variant.image_url` | Variant-specific image (falls back to product `image_url`) |
| `weight` | `variant.weight` | Kilograms, float |
| `barcode` | `variant.barcode` | UPC / EAN |

#### Sale price semantics (WooCommerce-style)

`price` is the regular price; `sale_price` is the discounted price. When
both are present and `sale_price < price`, the construct normalizes to:

- `variant.price` ← `sale_price` (what the customer pays)
- `variant.compare_at_price` ← `price` (Shopify's strike-through "was")

When only `price` is present, the variant is not on sale and
`compare_at_price` is `null`. When `sale_price >= price` the validator
emits `INVALID_SALE_PRICE` (see below).

If a variant row leaves either price column empty, the product row's
`price` / `sale_price` are used as the fallback.

The list of product-level `options` is reconstructed from the union of all
variant `option*_name` columns, preserving declaration order and
de-duplicating values.

### `images.csv`

| Column | Standard field | Notes |
| --- | --- | --- |
| `source_id` | (join key) | |
| `src` | `image.src` | Must be http(s); validator flags otherwise |
| `alt` | `image.alt` | |
| `position` | `image.position` | Images sorted ascending by position |

If `images.csv` has no rows for a `source_id`, the adapter falls back to
the product row's `image_url` and synthesizes a single image at position 1.

### `categories.csv`, `metafields.csv`

Accepted as paths in `.env` for forward compatibility; not currently
consumed by the CSV adapter.

## Validation rules

| Code | Rule |
| --- | --- |
| `MISSING_SOURCE_ID` | `source_id` empty |
| `MISSING_TITLE` | `title` empty |
| `MISSING_HANDLE` | `handle` empty |
| `DUPLICATE_HANDLE` | `handle` seen earlier in the same job |
| `INVALID_OPTION` | Option name or values list is empty |
| `MISSING_VARIANTS` | Product has no variant rows |
| `MISSING_SKU` | Variant `sku` is empty |
| `DUPLICATE_SKU` | Variant `sku` seen earlier in the same job |
| `INVALID_PRICE` | Variant price is empty, non-numeric, or negative |
| `INVALID_SALE_PRICE` | Variant `compare_at_price` (the "was" price) is not strictly greater than `price` |
| `MISSING_OPTION_VALUE` | Variant missing a value for a product-level option |
| `INVALID_IMAGE_URL` | Image `src` is not a valid http(s) URL |

## Checksum

`apps/migrations_core/services/checksum.py` computes:

```
sha256( json.dumps(standard_product.to_dict(), sort_keys=True, separators=(",",":") ) )
```

The compact separators + sort_keys make output stable across Python
versions. `update` mode compares the recomputed checksum to
`MigratedObject.checksum` and skips identical rows.
