import unittest

from app.core.exceptions import ScrumDomainException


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
