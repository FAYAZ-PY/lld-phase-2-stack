import unittest
from uuid import UUID

from app.core.exceptions import WorkItemNotFoundException
from app.services.work_item_service import WorkItemService


class TransitionScalarResult:
    def __init__(self, value):
        self.value = value

    def scalar_one_or_none(self):
        return self.value

    def scalars(self):
        return TransitionScalarsResult(self.value)


class TransitionScalarsResult:
    def __init__(self, value):
        self.value = value

    def all(self):
        return self.value


class TransitionAsyncSession:
    def __init__(self, item):
        self.item = item
        self.execute_count = 0
        self.committed = False
        self.refreshed = None

    async def execute(self, _statement):
        self.execute_count += 1
        if self.execute_count == 1:
            return TransitionScalarResult(self.item)
        return TransitionScalarResult(["DONE", "DONE"])

    async def commit(self):
        self.committed = True

    async def refresh(self, item):
        self.refreshed = item


class WorkItemTransitionServiceTests(unittest.TestCase):
    def test_loads_item_and_children_then_commits_and_refreshes(self) -> None:
        async def run_test():
            item_id = UUID("11111111-1111-1111-1111-111111111111")
            user_id = UUID("22222222-2222-2222-2222-222222222222")
            item = type(
                "WorkItem",
                (),
                {"id": item_id, "status": "IN_PROGRESS"},
            )()
            db = TransitionAsyncSession(item)

            updated = await WorkItemService().transition_status(
                db=db,
                item_id=item_id,
                target_status="DONE",
                current_user_id=user_id,
            )

            self.assertEqual(db.execute_count, 2)
            self.assertEqual(updated.status, "DONE")
            self.assertTrue(db.committed)
            self.assertIs(db.refreshed, item)

        import asyncio

        asyncio.run(run_test())

    def test_reports_missing_work_item_during_transition(self) -> None:
        async def run_test():
            item_id = UUID("33333333-3333-3333-3333-333333333333")
            user_id = UUID("22222222-2222-2222-2222-222222222222")
            db = TransitionAsyncSession(item=None)

            with self.assertRaises(WorkItemNotFoundException) as context:
                await WorkItemService().transition_status(
                    db=db,
                    item_id=item_id,
                    target_status="DONE",
                    current_user_id=user_id,
                )

            self.assertEqual(db.execute_count, 1)
            self.assertEqual(
                context.exception.details,
                {"work_item_id": str(item_id)},
            )
            self.assertFalse(db.committed)
            self.assertIsNone(db.refreshed)

        import asyncio

        asyncio.run(run_test())
