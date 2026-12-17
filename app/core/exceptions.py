from typing import Any, Dict, Optional


class ScrumDomainException(Exception):
    """Base exception for all domain-specific errors."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details if details is not None else {}
