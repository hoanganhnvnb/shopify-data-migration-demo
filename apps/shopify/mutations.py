"""GraphQL operation strings used by the Shopify importers.

Kept separate from the client so the transport layer doesn't carry any
mutation-specific knowledge. Mutation keys (the field name nested inside
``data``) are exposed alongside each string so callers can pass them to
:func:`apps.shopify.exceptions.parse_user_errors`.
"""

from __future__ import annotations

SHOP_PING_QUERY = """
query ShopPing {
  shop {
    name
    myshopifyDomain
  }
}
"""

PRODUCT_CREATE_KEY = "productCreate"
PRODUCT_CREATE_MUTATION = """
mutation ProductCreate($product: ProductCreateInput!) {
  productCreate(product: $product) {
    product {
      id
      handle
      title
    }
    userErrors {
      field
      message
    }
  }
}
"""

PRODUCT_VARIANTS_BULK_CREATE_KEY = "productVariantsBulkCreate"
PRODUCT_VARIANTS_BULK_CREATE_MUTATION = """
mutation ProductVariantsBulkCreate($productId: ID!, $variants: [ProductVariantsBulkInput!]!) {
  productVariantsBulkCreate(productId: $productId, variants: $variants) {
    productVariants {
      id
      sku
    }
    userErrors {
      field
      message
    }
  }
}
"""

PRODUCT_CREATE_MEDIA_KEY = "productCreateMedia"
PRODUCT_CREATE_MEDIA_MUTATION = """
mutation ProductCreateMedia($productId: ID!, $media: [CreateMediaInput!]!) {
  productCreateMedia(productId: $productId, media: $media) {
    media {
      id
      alt
    }
    mediaUserErrors {
      field
      message
    }
  }
}
"""
