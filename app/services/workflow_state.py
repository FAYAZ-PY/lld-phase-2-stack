from abc import ABC, abstractmethod
from typing import List, Set

from app.core.exceptions import InvalidStateTransitionException


class WorkItemState(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def allowed_transitions(self) -> Set[str]:
        pass

    def validate_transition(
        self,
        target_status: str,
        child_statuses: List[str],
    ) -> None:
        if target_status not in self.allowed_transitions:
            raise InvalidStateTransitionException(
                current_status=self.name,
                target_status=target_status,
                reason=(
                    f"Allowed transitions from '{self.name}' are: "
                    f"{list(self.allowed_transitions)}"
                ),
            )

        if target_status == "DONE":
            incomplete_children = [
                status for status in child_statuses if status != "DONE"
            ]
            if incomplete_children:
                raise InvalidStateTransitionException(
                    current_status=self.name,
                    target_status=target_status,
                    reason=(
                        "Cannot mark item as DONE while "
                        f"{len(incomplete_children)} child sub-tasks "
                        "remain incomplete."
                    ),
                )


class ToDoState(WorkItemState):
    @property
    def name(self) -> str:
        return "TO_DO"

    @property
    def allowed_transitions(self) -> Set[str]:
        return {"IN_PROGRESS", "DONE"}


class InProgressState(WorkItemState):
    @property
    def name(self) -> str:
        return "IN_PROGRESS"

    @property
    def allowed_transitions(self) -> Set[str]:
        return {"TO_DO", "REVIEW", "DONE"}


class ReviewState(WorkItemState):
    @property
    def name(self) -> str:
        return "REVIEW"

    @property
    def allowed_transitions(self) -> Set[str]:
        return {"IN_PROGRESS", "DONE"}


class DoneState(WorkItemState):
    @property
    def name(self) -> str:
        return "DONE"

    @property
    def allowed_transitions(self) -> Set[str]:
        return {"IN_PROGRESS"}


class WorkflowStateFactory:
    _STATES = {
        "TO_DO": ToDoState(),
        "IN_PROGRESS": InProgressState(),
        "REVIEW": ReviewState(),
        "DONE": DoneState(),
    }

    @classmethod
    def get_state(cls, status_name: str) -> WorkItemState:
        state = cls._STATES.get(status_name.upper())
        if not state:
            raise InvalidStateTransitionException(
                current_status=status_name,
                target_status="UNKNOWN",
                reason=f"Status '{status_name}' is not a recognized workflow state.",
            )
        return state
