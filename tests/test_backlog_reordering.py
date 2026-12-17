import unittest
from uuid import UUID

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models.base import Base
from app.models.project import ProjectModel
from app.models.work_item import WorkItemModel
from app.services.sprint_service import SprintService


class BacklogReorderAsyncSession:
    def __init__(self):
        self.statements = []
        self.committed = False

    async def execute(self, statement):
        self.statements.append(statement)

    async def commit(self):
        self.committed = True


class BacklogReorderingTests(unittest.TestCase):
    def test_persists_positions_for_items_in_requested_project(self) -> None:
        async def run_test():
            project_id = UUID("11111111-1111-1111-1111-111111111111")
            item_positions = {
                UUID("22222222-2222-2222-2222-222222222222"): 1,
                UUID("33333333-3333-3333-3333-333333333333"): 2,
            }
            db = BacklogReorderAsyncSession()

            await SprintService().reorder_backlog(
                db=db,
                project_id=project_id,
                item_order_map=item_positions,
            )

            self.assertEqual(len(db.statements), len(item_positions))
            for statement, (item_id, position) in zip(
                db.statements,
                item_positions.items(),
            ):
                compiled = statement.compile()
                self.assertIn("work_items.project_id", str(compiled))
                self.assertIn(item_id, compiled.params.values())
                self.assertIn(project_id, compiled.params.values())
                self.assertIn(position, compiled.params.values())
            self.assertTrue(db.committed)

        import asyncio

        asyncio.run(run_test())

    def test_does_not_update_item_from_another_project(self) -> None:
        async def run_test():
            engine = create_engine("sqlite:///:memory:")
            Base.metadata.create_all(engine)

            requested_project_id = UUID(
                "11111111-1111-1111-1111-111111111111"
            )
            other_project_id = UUID(
                "22222222-2222-2222-2222-222222222222"
            )
            other_item_id = UUID("33333333-3333-3333-3333-333333333333")

            with Session(engine) as session:
                session.add_all(
                    [
                        ProjectModel(id=requested_project_id, key="REQ"),
                        ProjectModel(id=other_project_id, key="OTHER"),
                        WorkItemModel(
                            id=other_item_id,
                            ticket_key="OTHER-1",
                            title="Other project's item",
                            description=None,
                            item_type="TASK",
                            status="TO_DO",
                            priority="MEDIUM",
                            story_points=None,
                            project_id=other_project_id,
                            sprint_id=None,
                            assignee_id=None,
                            parent_id=None,
                            reporter_id=UUID(
                                "44444444-4444-4444-4444-444444444444"
                            ),
                            position=7,
                        ),
                    ]
                )
                session.commit()

                class AsyncSessionAdapter:
                    async def execute(self, statement):
                        return session.execute(statement)

                    async def commit(self):
                        session.commit()

                await SprintService().reorder_backlog(
                    db=AsyncSessionAdapter(),
                    project_id=requested_project_id,
                    item_order_map={other_item_id: 1},
                )

                session.expire_all()
                item = session.get(WorkItemModel, other_item_id)
                self.assertEqual(item.position, 7)

            engine.dispose()

        import asyncio

        asyncio.run(run_test())

    def test_accepts_empty_position_map_without_item_updates(self) -> None:
        async def run_test():
            project_id = UUID("11111111-1111-1111-1111-111111111111")
            db = BacklogReorderAsyncSession()

            await SprintService().reorder_backlog(
                db=db,
                project_id=project_id,
                item_order_map={},
            )

            self.assertEqual(db.statements, [])
            self.assertTrue(db.committed)

        import asyncio

        asyncio.run(run_test())
