from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.work_item import WorkItemModel
from app.schemas.work_item import (
    WorkItemCreate,
    WorkItemResponse,
    WorkItemStatusUpdate,
)
from app.services.work_item_service import WorkItemService

router = APIRouter(
    prefix="/projects/{project_id}/work-items",
    tags=["Work Items"],
)
work_item_service = WorkItemService()


async def get_current_user_id() -> UUID:
    return UUID("11111111-1111-1111-1111-111111111111")


@router.post(
    "",
    response_model=WorkItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_work_item(
    project_id: UUID,
    schema: WorkItemCreate,
    db: AsyncSession = Depends(get_db),
    current_user_id: UUID = Depends(get_current_user_id),
) -> WorkItemModel:
    return await work_item_service.create_work_item(
        db=db,
        project_id=project_id,
        schema=schema,
        creator_id=current_user_id,
    )


@router.patch(
    "/{item_id}/status",
    response_model=WorkItemResponse,
)
async def transition_work_item_status(
    project_id: UUID,
    item_id: UUID,
    schema: WorkItemStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user_id: UUID = Depends(get_current_user_id),
) -> WorkItemModel:
    return await work_item_service.transition_status(
        db=db,
        item_id=item_id,
        target_status=schema.status.value,
        current_user_id=current_user_id,
    )
