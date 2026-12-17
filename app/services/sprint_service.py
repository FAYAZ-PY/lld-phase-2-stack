from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.sprint import SprintModel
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
