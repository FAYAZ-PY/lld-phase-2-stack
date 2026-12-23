from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ScrumDomainException,
    WorkItemNotFoundException,
)
from app.models.project import ProjectModel
from app.models.work_item import WorkItemModel
from app.schemas.work_item import WorkItemCreate


class WorkItemService:
    async def _get_next_ticket_number(
        self, db: AsyncSession, project_id: UUID
    ) -> str:
        project_result = await db.execute(
            select(ProjectModel).where(ProjectModel.id == project_id)
        )
        project = project_result.scalar_one_or_none()
        if not project:
            raise ScrumDomainException(f"Project '{project_id}' not found.")

        count_result = await db.execute(
            select(func.count(WorkItemModel.id)).where(
                WorkItemModel.project_id == project_id
            )
        )
        total_items = count_result.scalar() or 0
        return f"{project.key}-{total_items + 1}"

    async def create_work_item(
        self,
        db: AsyncSession,
        project_id: UUID,
        schema: WorkItemCreate,
        creator_id: UUID,
    ) -> WorkItemModel:
        ticket_key = await self._get_next_ticket_number(db, project_id)

        if schema.parent_id:
            parent_result = await db.execute(
                select(WorkItemModel).where(
                    WorkItemModel.id == schema.parent_id
                )
            )
            parent = parent_result.scalar_one_or_none()
            if not parent:
                raise WorkItemNotFoundException(str(schema.parent_id))

        work_item = WorkItemModel(
            ticket_key=ticket_key,
            title=schema.title,
            description=schema.description,
            item_type=schema.item_type.value,
            status=schema.status.value,
            priority=schema.priority.value,
            story_points=schema.story_points,
            project_id=project_id,
            sprint_id=schema.sprint_id,
            assignee_id=schema.assignee_id,
            parent_id=schema.parent_id,
            reporter_id=creator_id,
        )

        db.add(work_item)
        await db.commit()
        await db.refresh(work_item)
        return work_item
