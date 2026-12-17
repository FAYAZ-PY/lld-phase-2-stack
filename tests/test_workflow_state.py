import unittest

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
