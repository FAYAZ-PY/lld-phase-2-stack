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
from app.services.workflow_state import WorkflowStateFactory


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

    async def transition_status(
        self,
        db: AsyncSession,
        item_id: UUID,
        target_status: str,
        current_user_id: UUID,
    ) -> WorkItemModel:
        del current_user_id

        item_result = await db.execute(
            select(WorkItemModel).where(WorkItemModel.id == item_id)
        )
        item = item_result.scalar_one_or_none()
        if not item:
            raise WorkItemNotFoundException(str(item_id))

        children_result = await db.execute(
            select(WorkItemModel.status).where(
                WorkItemModel.parent_id == item_id
            )
        )
        child_statuses = list(children_result.scalars().all())

        current_state = WorkflowStateFactory.get_state(item.status)
        current_state.validate_transition(
            target_status,
            child_statuses=child_statuses,
        )

        item.status = target_status
        await db.commit()
        await db.refresh(item)
        return item

    async def assign_user(
        self,
        db: AsyncSession,
        item_id: UUID,
        assignee_id: UUID | None,
        current_user_id: UUID,
    ) -> WorkItemModel:
        del current_user_id

        item_result = await db.execute(
            select(WorkItemModel).where(WorkItemModel.id == item_id)
        )
        item = item_result.scalar_one_or_none()
        if not item:
            raise WorkItemNotFoundException(str(item_id))

        item.assignee_id = assignee_id
        await db.commit()
        await db.refresh(item)
        return item
