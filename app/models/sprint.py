from datetime import date
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class SprintModel(Base):
    __tablename__ = "sprints"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str]
    goal: Mapped[Optional[str]]
    start_date: Mapped[date]
    end_date: Mapped[date]
    status: Mapped[str]
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id"))
