"""Domain exceptions for the toolkit."""


class AzengError(Exception):
    """Base exception for expected toolkit failures."""


class ConfigurationError(AzengError):
    """Raised when configuration cannot be loaded or is invalid."""
