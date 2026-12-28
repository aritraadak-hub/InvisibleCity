"""Domain-specific exceptions for InvisibleCity."""


class InvisibleCityError(Exception):
    """Base application exception."""


class DatabaseConfigurationError(InvisibleCityError):
    """Raised when DATABASE_URL is missing or invalid."""


class SpatialValidationError(InvisibleCityError):
    """Raised when spatial geometry or CRS input fails validation."""


class PermissionDeniedError(InvisibleCityError):
    """Raised when a user lacks required role permissions."""
