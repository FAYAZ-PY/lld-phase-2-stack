from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class WorkItemType(str, Enum):
    EPIC = "EPIC"
    STORY = "STORY"
    TASK = "TASK"


class WorkItemStatus(str, Enum):
    TO_DO = "TO_DO"
    IN_PROGRESS = "IN_PROGRESS"
    REVIEW = "REVIEW"
    DONE = "DONE"


class WorkItemPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class WorkItemCreate(BaseModel):
    title: str
    description: Optional[str] = None
    item_type: WorkItemType = WorkItemType.STORY
    status: WorkItemStatus = WorkItemStatus.TO_DO
    priority: WorkItemPriority = WorkItemPriority.MEDIUM
    story_points: Optional[int] = None
    sprint_id: Optional[UUID] = None
    assignee_id: Optional[UUID] = None
    parent_id: Optional[UUID] = None


class WorkItemStatusUpdate(BaseModel):
    status: WorkItemStatus


class WorkItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    ticket_key: str
    title: str
    description: Optional[str]
    item_type: WorkItemType
    status: WorkItemStatus
    priority: WorkItemPriority
    story_points: Optional[int]
    project_id: UUID
    sprint_id: Optional[UUID]
    assignee_id: Optional[UUID]
    parent_id: Optional[UUID]
    reporter_id: UUID
    position: int
