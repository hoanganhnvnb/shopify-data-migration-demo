"""Models for the Shopify destination stores."""

from __future__ import annotations

from django.db import models


class Store(models.Model):
    """A Shopify destination store that migration jobs write into.

    Access tokens are intentionally not stored here. They are read from the
    process environment at run time (see ``.env.example``).
    """

    name = models.CharField(max_length=255)
    domain = models.CharField(max_length=255, unique=True)
    api_version = models.CharField(max_length=16, default="2026-01")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name",)

    def __str__(self) -> str:
        return f"{self.name} ({self.domain})"
