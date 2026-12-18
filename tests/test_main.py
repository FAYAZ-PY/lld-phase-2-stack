import unittest

from app.core.exceptions import (
    InvalidStateTransitionException,
    PermissionDeniedException,
    ScrumDomainException,
    SprintStateConflictException,
    WorkItemNotFoundException,
)
from app.main import app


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
