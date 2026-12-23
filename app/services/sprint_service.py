from typing import Dict, Optional
from uuid import UUID

from sqlalchemy import and_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ScrumDomainException, SprintStateConflictException
from app.models.sprint import SprintModel
from app.models.work_item import WorkItemModel
from app.schemas.sprint import SprintCreate


class SprintService:
    async def create_sprint(
        self,
        db: AsyncSession,
        project_id: UUID,
        schema: SprintCreate,
    ) -> SprintModel:
        sprint = SprintModel(
            name=schema.name,
            goal=schema.goal,
            start_date=schema.start_date,
            end_date=schema.end_date,
            status="PLANNED",
            project_id=project_id,
        )

        db.add(sprint)
        await db.commit()
        await db.refresh(sprint)
        return sprint

    async def complete_sprint(
        self,
        db: AsyncSession,
        sprint_id: UUID,
        target_sprint_id: Optional[UUID] = None,
    ) -> SprintModel:
        sprint_result = await db.execute(
            select(SprintModel).where(SprintModel.id == sprint_id)
        )
        sprint = sprint_result.scalar_one_or_none()
        if not sprint or sprint.status != "ACTIVE":
            raise SprintStateConflictException(
                sprint_id=str(sprint_id),
                message="Only ACTIVE sprints can be completed.",
            )

        await db.execute(
            update(WorkItemModel)
            .where(
                and_(
                    WorkItemModel.sprint_id == sprint_id,
                    WorkItemModel.status != "DONE",
                )
            )
            .values(sprint_id=target_sprint_id)
        )

        sprint.status = "COMPLETED"
        await db.commit()
        await db.refresh(sprint)
        return sprint

    async def start_sprint(
        self,
        db: AsyncSession,
        sprint_id: UUID,
        project_id: UUID,
    ) -> SprintModel:
        active_result = await db.execute(
            select(SprintModel).where(
                and_(
                    SprintModel.project_id == project_id,
                    SprintModel.status == "ACTIVE",
                )
            )
        )
        if active_result.scalar_one_or_none():
            raise SprintStateConflictException(
                sprint_id=str(sprint_id),
                message=(
                    "Cannot start sprint: another sprint is currently ACTIVE "
                    "in this project."
                ),
            )

        sprint_result = await db.execute(
            select(SprintModel).where(SprintModel.id == sprint_id)
        )
        sprint = sprint_result.scalar_one_or_none()
        if not sprint:
            raise ScrumDomainException(f"Sprint '{sprint_id}' not found.")

        if sprint.status != "PLANNED":
            raise SprintStateConflictException(
                sprint_id=str(sprint_id),
                message=(
                    "Only PLANNED sprints can be started. "
                    f"Current status: '{sprint.status}'."
                ),
            )

        sprint.status = "ACTIVE"
        await db.commit()
        await db.refresh(sprint)
        return sprint

    async def reorder_backlog(
        self,
        db: AsyncSession,
        project_id: UUID,
        item_order_map: Dict[UUID, int],
    ) -> None:
        for item_id, position in item_order_map.items():
            await db.execute(
                update(WorkItemModel)
                .where(
                    and_(
                        WorkItemModel.id == item_id,
                        WorkItemModel.project_id == project_id,
                    )
                )
                .values(position=position)
            )
        await db.commit()
