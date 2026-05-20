"""Stable hashing of a standard product for change detection."""

from __future__ import annotations

import hashlib
import json

from apps.migrations_core.constructs import StandardProduct


def compute_checksum(product: StandardProduct) -> str:
    """Return a stable SHA256 hex digest for ``product``.

    ``sort_keys=True`` plus the compact ``separators`` make the serialization
    deterministic across runs and Python versions, so the same input always
    produces the same digest.
    """
    payload = json.dumps(product.to_dict(), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
