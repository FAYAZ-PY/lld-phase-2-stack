import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID

from fastapi import Request
from fastapi.exceptions import HTTPException

from app.core.exceptions import (
    InvalidStateTransitionException,
    PermissionDeniedException,
    ScrumDomainException,
    SprintStateConflictException,
    WorkItemNotFoundException,
)
from app.main import app
from app.services.work_item_service import WorkItemService


class MainApplicationTests(unittest.TestCase):
    def test_registers_domain_exception_handlers(self) -> None:
        exception_types = (
            WorkItemNotFoundException,
            InvalidStateTransitionException,
            SprintStateConflictException,
            PermissionDeniedException,
            ScrumDomainException,
        )

        for exception_type in exception_types:
            with self.subTest(exception_type=exception_type):
                self.assertIn(exception_type, app.exception_handlers)


class ServiceHttpBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def test_domain_violation_is_translated_by_registered_handler(self) -> None:
        item_id = UUID("11111111-1111-1111-1111-111111111111")
        current_user_id = UUID("22222222-2222-2222-2222-222222222222")
        item = SimpleNamespace(id=item_id, status="TO_DO")
        item_result = SimpleNamespace(scalar_one_or_none=lambda: item)
        children_result = SimpleNamespace(
            scalars=lambda: SimpleNamespace(all=lambda: [])
        )
        db = SimpleNamespace(
            execute=AsyncMock(side_effect=[item_result, children_result])
        )

        with self.assertRaises(InvalidStateTransitionException) as context:
            await WorkItemService().transition_status(
                db=db,
                item_id=item_id,
                target_status="REVIEW",
                current_user_id=current_user_id,
            )

        exception = context.exception
        self.assertNotIsInstance(exception, HTTPException)
        handler = app.exception_handlers[InvalidStateTransitionException]
        response = await handler(Request({"type": "http"}), exception)
        payload = json.loads(response.body)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(payload["error"], "INVALID_STATE_TRANSITION")
        self.assertEqual(payload["message"], exception.message)
        self.assertEqual(payload["details"], exception.details)
