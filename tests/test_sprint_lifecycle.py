import unittest
from datetime import date
from uuid import UUID

from app.schemas.sprint import SprintCreate
from app.services.sprint_service import SprintService


class SprintAsyncSession:
    def __init__(self):
        self.added = None
        self.committed = False
        self.refreshed = None

    def add(self, sprint):
        self.added = sprint

    async def commit(self):
        self.committed = True

    async def refresh(self, sprint):
        self.refreshed = sprint


class SprintLifecycleTests(unittest.TestCase):
    def test_creates_planned_sprint(self) -> None:
        async def run_test():
            project_id = UUID("11111111-1111-1111-1111-111111111111")
            db = SprintAsyncSession()
            schema = SprintCreate(
                name="Sprint 1",
                goal="Deliver the first increment",
                start_date=date(2026, 1, 1),
                end_date=date(2026, 1, 14),
            )

            sprint = await SprintService().create_sprint(
                db=db,
                project_id=project_id,
                schema=schema,
            )

            self.assertEqual(sprint.name, "Sprint 1")
            self.assertEqual(sprint.goal, "Deliver the first increment")
            self.assertEqual(sprint.start_date, date(2026, 1, 1))
            self.assertEqual(sprint.end_date, date(2026, 1, 14))
            self.assertEqual(sprint.status, "PLANNED")
            self.assertEqual(sprint.project_id, project_id)
            self.assertIs(db.added, sprint)
            self.assertTrue(db.committed)
            self.assertIs(db.refreshed, sprint)

        import asyncio

        asyncio.run(run_test())
