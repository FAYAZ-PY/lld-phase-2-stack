import asyncio
import json
import unittest

from fastapi import FastAPI, Request

from app.core.error_handlers import register_exception_handlers
from app.core.exceptions import (
    InvalidStateTransitionException,
    PermissionDeniedException,
    ScrumDomainException,
    SprintStateConflictException,
    WorkItemNotFoundException,
)


class ScrumDomainExceptionTests(unittest.TestCase):
    def test_exposes_message_and_supplied_details(self) -> None:
        details = {"work_item_id": "WI-1"}

        exception = ScrumDomainException("Work item is invalid", details)

        self.assertEqual(exception.message, "Work item is invalid")
        self.assertEqual(str(exception), "Work item is invalid")
        self.assertEqual(exception.details, details)

    def test_defaults_missing_details_to_empty_dict(self) -> None:
        exception = ScrumDomainException("Domain error")

        self.assertEqual(exception.details, {})


class WorkItemNotFoundHandlerTests(unittest.TestCase):
    def test_returns_not_found_response(self) -> None:
        app = FastAPI()
        register_exception_handlers(app)
        exception = WorkItemNotFoundException("WI-1")
        handler = app.exception_handlers[WorkItemNotFoundException]

        response = asyncio.run(handler(Request({"type": "http"}), exception))

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            json.loads(response.body),
            {
                "error": "NOT_FOUND",
                "message": "Work item with ID 'WI-1' was not found.",
                "details": {"work_item_id": "WI-1"},
            },
        )


class InvalidStateTransitionHandlerTests(unittest.TestCase):
    def test_returns_invalid_state_transition_response(self) -> None:
        app = FastAPI()
        register_exception_handlers(app)
        exception = InvalidStateTransitionException(
            current_status="TO_DO",
            target_status="REVIEW",
            reason="REVIEW requires starting the item from IN_PROGRESS.",
        )
        handler = app.exception_handlers[InvalidStateTransitionException]

        response = asyncio.run(handler(Request({"type": "http"}), exception))

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            json.loads(response.body),
            {
                "error": "INVALID_STATE_TRANSITION",
                "message": (
                    "Cannot transition from 'TO_DO' to 'REVIEW': "
                    "REVIEW requires starting the item from IN_PROGRESS."
                ),
                "details": {
                    "current_status": "TO_DO",
                    "target_status": "REVIEW",
                    "reason": "REVIEW requires starting the item from IN_PROGRESS.",
                },
            },
        )


class SprintStateConflictHandlerTests(unittest.TestCase):
    def test_returns_sprint_state_conflict_response(self) -> None:
        app = FastAPI()
        register_exception_handlers(app)
        exception = SprintStateConflictException(
            sprint_id="SPR-1",
            message="Cannot start sprint: another sprint is currently ACTIVE.",
        )
        handler = app.exception_handlers[SprintStateConflictException]

        response = asyncio.run(handler(Request({"type": "http"}), exception))

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            json.loads(response.body),
            {
                "error": "SPRINT_STATE_CONFLICT",
                "message": (
                    "Sprint state error for sprint 'SPR-1': "
                    "Cannot start sprint: another sprint is currently ACTIVE."
                ),
                "details": {
                    "sprint_id": "SPR-1",
                },
            },
        )


class PermissionDeniedHandlerTests(unittest.TestCase):
    def test_returns_permission_denied_response(self) -> None:
        app = FastAPI()
        register_exception_handlers(app)
        exception = PermissionDeniedException(
            user_id="USR-1",
            required_role="PRODUCT_OWNER",
            action="complete sprint",
        )
        handler = app.exception_handlers[PermissionDeniedException]

        response = asyncio.run(handler(Request({"type": "http"}), exception))

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            json.loads(response.body),
            {
                "error": "PERMISSION_DENIED",
                "message": (
                    "User 'USR-1' lacks required role 'PRODUCT_OWNER' "
                    "to perform 'complete sprint'."
                ),
                "details": {
                    "user_id": "USR-1",
                    "required_role": "PRODUCT_OWNER",
                    "action": "complete sprint",
                },
            },
        )


class GenericDomainExceptionHandlerTests(unittest.TestCase):
    def test_returns_generic_domain_error_response(self) -> None:
        app = FastAPI()
        register_exception_handlers(app)
        exception = ScrumDomainException(
            "Project configuration is invalid",
            {"project_id": "PRJ-1"},
        )
        handler = app.exception_handlers[ScrumDomainException]

        response = asyncio.run(handler(Request({"type": "http"}), exception))

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            json.loads(response.body),
            {
                "error": "DOMAIN_ERROR",
                "message": "Project configuration is invalid",
                "details": {"project_id": "PRJ-1"},
            },
        )
