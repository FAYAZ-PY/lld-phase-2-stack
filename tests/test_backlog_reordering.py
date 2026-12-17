import unittest
from uuid import UUID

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
