import unittest

from app.core.exceptions import InvalidStateTransitionException
from app.services.workflow_state import WorkflowStateFactory


class ValidWorkflowTransitionTests(unittest.TestCase):
    def test_all_defined_valid_transitions_are_accepted(self) -> None:
        valid_transitions = (
            ("TO_DO", "IN_PROGRESS"),
            ("TO_DO", "DONE"),
            ("IN_PROGRESS", "TO_DO"),
            ("IN_PROGRESS", "REVIEW"),
            ("IN_PROGRESS", "DONE"),
            ("REVIEW", "IN_PROGRESS"),
            ("REVIEW", "DONE"),
            ("DONE", "IN_PROGRESS"),
        )

        for current_status, target_status in valid_transitions:
            with self.subTest(
                current=current_status,
                target=target_status,
            ):
                state = WorkflowStateFactory.get_state(current_status)
                state.validate_transition(target_status, child_statuses=[])


class InvalidWorkflowTransitionTests(unittest.TestCase):
    def test_rejects_transitions_not_defined_for_current_state(self) -> None:
        invalid_transitions = (
            ("TO_DO", "REVIEW"),
            ("REVIEW", "TO_DO"),
            ("DONE", "TO_DO"),
            ("DONE", "REVIEW"),
        )

        for current_status, target_status in invalid_transitions:
            with self.subTest(
                current=current_status,
                target=target_status,
            ):
                state = WorkflowStateFactory.get_state(current_status)

                with self.assertRaises(
                    InvalidStateTransitionException
                ) as context:
                    state.validate_transition(
                        target_status,
                        child_statuses=[],
                    )

                self.assertEqual(
                    context.exception.details["current_status"],
                    current_status,
                )
                self.assertEqual(
                    context.exception.details["target_status"],
                    target_status,
                )

    def test_rejects_unrecognized_current_status(self) -> None:
        with self.assertRaises(InvalidStateTransitionException) as context:
            WorkflowStateFactory.get_state("BLOCKED")

        self.assertEqual(
            context.exception.details["current_status"],
            "BLOCKED",
        )
        self.assertEqual(
            context.exception.details["target_status"],
            "UNKNOWN",
        )
        self.assertIn(
            "not a recognized workflow state",
            context.exception.details["reason"],
        )

    def test_prevents_completion_with_incomplete_children(self) -> None:
        state = WorkflowStateFactory.get_state("IN_PROGRESS")

        with self.assertRaises(InvalidStateTransitionException) as context:
            state.validate_transition(
                "DONE",
                child_statuses=["DONE", "IN_PROGRESS", "TO_DO"],
            )

        exception = context.exception
        self.assertEqual(exception.details["current_status"], "IN_PROGRESS")
        self.assertEqual(exception.details["target_status"], "DONE")
        self.assertIn(
            "2 child sub-tasks remain incomplete",
            exception.details["reason"],
        )


class ChildCompletionWorkflowTests(unittest.TestCase):
    def test_allows_completion_when_all_children_are_done(self) -> None:
        state = WorkflowStateFactory.get_state("IN_PROGRESS")

        state.validate_transition(
            "DONE",
            child_statuses=["DONE", "DONE", "DONE"],
        )
