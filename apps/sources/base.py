"""Source adapter base class.

Adding a new source (WooCommerce, JSON, scraping output, ...) means
implementing :meth:`BaseSourceAdapter.iter_products` and registering the
adapter in :mod:`apps.sources.registry`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterator

from apps.migrations_core.constructs import StandardProduct


class BaseSourceAdapter(ABC):
    """Abstract base class for all source adapters."""

    #: Short identifier used in env (``SOURCE_TYPE``) and CLI (``--source``).
    name: str = ""

    @abstractmethod
    def iter_products(self) -> Iterator[StandardProduct]:
        """Yield :class:`StandardProduct` instances one at a time."""
        raise NotImplementedError
