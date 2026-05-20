"""Exceptions and error helpers for the Shopify integration."""

from __future__ import annotations

from typing import Any


class ShopifyError(Exception):
    """Base error for everything in :mod:`apps.shopify`."""


class ShopifyTransportError(ShopifyError):
    """Raised when the HTTP request to Shopify fails or returns non-2xx."""


class ShopifyGraphQLError(ShopifyError):
    """Raised when the GraphQL response carries top-level ``errors``."""

    def __init__(self, message: str, errors: list[dict[str, Any]] | None = None) -> None:
        super().__init__(message)
        self.errors = errors or []


class ShopifyUserError(ShopifyError):
    """Raised for mutation ``userErrors`` (input/business rejection by Shopify)."""

    def __init__(self, message: str, user_errors: list[dict[str, Any]]) -> None:
        super().__init__(message)
        self.user_errors = user_errors


def parse_user_errors(payload: dict[str, Any], mutation_key: str) -> list[dict[str, Any]]:
    """Pull the ``userErrors`` list out of a mutation's ``data`` payload.

    Returns an empty list if the mutation succeeded; never raises. The caller
    decides whether to raise :class:`ShopifyUserError`.
    """
    if not isinstance(payload, dict):
        return []
    mutation = payload.get(mutation_key) or {}
    return list(mutation.get("userErrors") or [])
