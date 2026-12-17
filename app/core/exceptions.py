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


class InvalidStateTransitionException(ScrumDomainException):
    """Raised when a work item status transition violates workflow rules."""

    def __init__(
        self, current_status: str, target_status: str, reason: str
    ) -> None:
        super().__init__(
            message=(
                f"Cannot transition from '{current_status}' to '{target_status}': "
                f"{reason}"
            ),
            details={
                "current_status": current_status,
                "target_status": target_status,
                "reason": reason,
            },
        )


class SprintStateConflictException(ScrumDomainException):
    """Raised when a sprint operation conflicts with its lifecycle state."""

    def __init__(self, sprint_id: str, message: str) -> None:
        super().__init__(
            message=f"Sprint state error for sprint '{sprint_id}': {message}",
            details={"sprint_id": sprint_id},
        )


class PermissionDeniedException(ScrumDomainException):
    """Raised when a user lacks the required role for an action."""

    def __init__(self, user_id: str, required_role: str, action: str) -> None:
        super().__init__(
            message=(
                f"User '{user_id}' lacks required role '{required_role}' "
                f"to perform '{action}'."
            ),
            details={
                "user_id": user_id,
                "required_role": required_role,
                "action": action,
            },
        )
