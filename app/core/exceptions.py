from typing import Any, Dict, Optional


class ScrumDomainException(Exception):
    """Base exception for all domain-specific errors."""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details if details is not None else {}


class WorkItemNotFoundException(ScrumDomainException):
    """Raised when a requested work item does not exist."""

    def __init__(self, work_item_id: str) -> None:
        super().__init__(
            message=f"Work item with ID '{work_item_id}' was not found.",
            details={"work_item_id": work_item_id},
        )
