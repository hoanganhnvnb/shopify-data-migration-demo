"""Exceptions raised by source adapters."""


class SourceError(Exception):
    """Base error for source adapters."""


class SourceConfigError(SourceError):
    """Raised when a source adapter is misconfigured (missing files, etc.)."""


class SourceParseError(SourceError):
    """Raised when source data cannot be parsed into the standard construct."""
