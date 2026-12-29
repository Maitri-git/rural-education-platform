"""Domain exceptions raised by service layer operations."""


class DomainError(Exception):
    """Base exception for application domain errors."""


class DriveNotFoundError(DomainError):
    """Raised when an education drive does not exist."""


class IdempotencyConflictError(DomainError):
    """Raised when an Idempotency-Key is reused with a different request payload."""


class DuplicateRegistrationError(DomainError):
    """Raised when a student is already registered for the target drive."""


class DriveCapacityExceededError(DomainError):
    """Raised when an education drive has reached its maximum capacity."""


class DriveUnavailableError(DomainError):
    """Raised when an education drive is not open for registrations."""
