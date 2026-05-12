"""Simplified custom exception for the Document Portal application."""


class DocumentPortalException(Exception):
    """Application-level exception with a message and optional cause.

    Args:
        message: Human-readable error description.
        cause: Optional underlying exception that triggered this error.
    """

    def __init__(self, message: str, cause: Exception | None = None):
        self.error_message = message
        self.cause = cause
        super().__init__(message)

    def __str__(self) -> str:
        base = f"DocumentPortalException: {self.error_message}"
        if self.cause:
            return f"{base} (caused by: {type(self.cause).__name__}: {self.cause})"
        return base

    def __repr__(self) -> str:
        return f"DocumentPortalException(message={self.error_message!r}, cause={self.cause!r})"
