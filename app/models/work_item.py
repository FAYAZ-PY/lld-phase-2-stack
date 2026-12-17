from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class WorkItemModel(Base):
    __tablename__ = "work_items"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    ticket_key: Mapped[str]
    title: Mapped[str]
    description: Mapped[Optional[str]]
    item_type: Mapped[str]
    status: Mapped[str]
    priority: Mapped[str]
    story_points: Mapped[Optional[int]]
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id"))
    sprint_id: Mapped[Optional[UUID]]
    assignee_id: Mapped[Optional[UUID]]
    parent_id: Mapped[Optional[UUID]]
    reporter_id: Mapped[UUID]
    position: Mapped[int] = mapped_column(default=0)
