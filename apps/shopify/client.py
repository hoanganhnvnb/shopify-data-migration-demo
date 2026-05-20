"""Thin HTTP client for the Shopify Admin GraphQL API.

The client owns transport concerns only: URL construction, authentication,
network/transport retries, and turning GraphQL-level errors into typed
exceptions. Mutation-specific behavior (userErrors handling, response
shape interpretation) belongs to the callers in :mod:`apps.shopify`.
"""

from __future__ import annotations

import logging
import time
from typing import Any

import requests
from django.conf import settings

from .exceptions import ShopifyGraphQLError, ShopifyTransportError
from .mutations import SHOP_PING_QUERY

_logger = logging.getLogger(__name__)

_RETRYABLE_STATUSES = {429, 500, 502, 503, 504}
_THROTTLED_CODE = "THROTTLED"


class ShopifyClient:
    """Minimal GraphQL client for the Shopify Admin API."""

    def __init__(
        self,
        *,
        store_domain: str,
        access_token: str,
        api_version: str,
        timeout: float = 30.0,
        max_attempts: int = 4,
        backoff_seconds: float = 1.0,
        session: requests.Session | None = None,
    ) -> None:
        if not store_domain:
            raise ValueError("store_domain is required")
        if not access_token:
            raise ValueError("access_token is required")
        self.store_domain = store_domain
        self.access_token = access_token
        self.api_version = api_version
        self.timeout = timeout
        self.max_attempts = max_attempts
        self.backoff_seconds = backoff_seconds
        self._session = session or requests.Session()

    @classmethod
    def from_env(cls) -> "ShopifyClient":
        """Build a client from Django settings (which read .env)."""
        return cls(
            store_domain=settings.SHOPIFY_STORE_DOMAIN,
            access_token=settings.SHOPIFY_ADMIN_ACCESS_TOKEN,
            api_version=settings.SHOPIFY_API_VERSION,
        )

    @property
    def endpoint(self) -> str:
        return f"https://{self.store_domain}/admin/api/{self.api_version}/graphql.json"

    def execute(self, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send a GraphQL operation and return the parsed ``data`` payload.

        Raises:
            ShopifyTransportError: on network failure or non-2xx after retries.
            ShopifyGraphQLError: when the response carries top-level ``errors``.
        """
        body = {"query": query, "variables": variables or {}}
        headers = {
            "Content-Type": "application/json",
            "X-Shopify-Access-Token": self.access_token,
        }

        for attempt in range(1, self.max_attempts + 1):
            try:
                response = self._session.post(
                    self.endpoint, json=body, headers=headers, timeout=self.timeout
                )
            except requests.RequestException as exc:
                if attempt == self.max_attempts:
                    raise ShopifyTransportError(f"Network error: {exc}") from exc
                self._sleep(attempt, reason=f"network error: {exc}")
                continue

            if response.status_code in _RETRYABLE_STATUSES and attempt < self.max_attempts:
                self._sleep(attempt, reason=f"http {response.status_code}")
                continue

            if response.status_code >= 400:
                raise ShopifyTransportError(
                    f"Shopify returned HTTP {response.status_code}: {response.text[:500]}"
                )

            payload = response.json()
            errors = payload.get("errors") or []
            if errors:
                if self._is_throttled(errors) and attempt < self.max_attempts:
                    self._sleep(attempt, reason="throttled")
                    continue
                raise ShopifyGraphQLError(
                    "GraphQL errors: "
                    + "; ".join(e.get("message", "<no message>") for e in errors),
                    errors=errors,
                )
            return payload.get("data") or {}

        # Defensive: loop should always exit via return/raise above.
        raise ShopifyTransportError("Exhausted retries without a definitive response.")

    def ping(self) -> str:
        """Return the destination store's display name (smoke test)."""
        data = self.execute(SHOP_PING_QUERY)
        return (data.get("shop") or {}).get("name") or ""

    # --- internals --------------------------------------------------------

    def _sleep(self, attempt: int, *, reason: str) -> None:
        delay = self.backoff_seconds * (2 ** (attempt - 1))
        _logger.warning(
            "Retrying Shopify request (attempt %s/%s) after %.1fs: %s",
            attempt,
            self.max_attempts,
            delay,
            reason,
        )
        time.sleep(delay)

    @staticmethod
    def _is_throttled(errors: list[dict[str, Any]]) -> bool:
        for err in errors:
            code = (err.get("extensions") or {}).get("code")
            if code == _THROTTLED_CODE:
                return True
        return False
