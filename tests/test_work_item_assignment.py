import unittest
from uuid import UUID

from app.core.exceptions import WorkItemNotFoundException
from app.services.work_item_service import WorkItemService


class AssignmentScalarResult:
    def __init__(self, value):
        self.value = value

    def scalar_one_or_none(self):
        return self.value


class AssignmentAsyncSession:
    def __init__(self, item):
        self.item = item
        self.execute_count = 0
        self.committed = False
        self.refreshed = None

    async def execute(self, _statement):
        self.execute_count += 1
        return AssignmentScalarResult(self.item)

    async def commit(self):
        self.committed = True

    async def refresh(self, item):
        self.refreshed = item


class WorkItemAssignmentTests(unittest.TestCase):
    def test_assigns_existing_work_item_to_user(self) -> None:
        async def run_test():
            item_id = UUID("11111111-1111-1111-1111-111111111111")
            assignee_id = UUID("22222222-2222-2222-2222-222222222222")
            current_user_id = UUID("33333333-3333-3333-3333-333333333333")
            item = type(
                "WorkItem",
                (),
                {"id": item_id, "assignee_id": None},
            )()
            db = AssignmentAsyncSession(item)

            updated = await WorkItemService().assign_user(
                db=db,
                item_id=item_id,
                assignee_id=assignee_id,
                current_user_id=current_user_id,
            )

            self.assertEqual(db.execute_count, 1)
            self.assertEqual(updated.assignee_id, assignee_id)
            self.assertTrue(db.committed)
            self.assertIs(db.refreshed, item)
            self.assertIs(updated, item)

        import asyncio

        asyncio.run(run_test())

    def test_reports_missing_work_item_during_assignment(self) -> None:
        async def run_test():
            item_id = UUID("44444444-4444-4444-4444-444444444444")
            assignee_id = UUID("22222222-2222-2222-2222-222222222222")
            current_user_id = UUID(
                "33333333-3333-3333-3333-333333333333"
            )
            db = AssignmentAsyncSession(item=None)

            with self.assertRaises(WorkItemNotFoundException) as context:
                await WorkItemService().assign_user(
                    db=db,
                    item_id=item_id,
                    assignee_id=assignee_id,
                    current_user_id=current_user_id,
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

    def test_unassigns_existing_work_item(self) -> None:
        async def run_test():
            item_id = UUID("11111111-1111-1111-1111-111111111111")
            existing_assignee_id = UUID(
                "22222222-2222-2222-2222-222222222222"
            )
            current_user_id = UUID(
                "33333333-3333-3333-3333-333333333333"
            )
            item = type(
                "WorkItem",
                (),
                {"id": item_id, "assignee_id": existing_assignee_id},
            )()
            db = AssignmentAsyncSession(item)

            updated = await WorkItemService().assign_user(
                db=db,
                item_id=item_id,
                assignee_id=None,
                current_user_id=current_user_id,
            )

            self.assertEqual(db.execute_count, 1)
            self.assertIsNone(updated.assignee_id)
            self.assertTrue(db.committed)
            self.assertIs(db.refreshed, item)
            self.assertIs(updated, item)

        import asyncio

        asyncio.run(run_test())
