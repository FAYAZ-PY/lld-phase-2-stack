import unittest
from uuid import UUID

from app.core.exceptions import ScrumDomainException, WorkItemNotFoundException
from app.schemas.work_item import (
    WorkItemCreate,
    WorkItemPriority,
    WorkItemStatus,
    WorkItemType,
)
from app.services.work_item_service import WorkItemService


class FakeScalarResult:
    def __init__(self, value):
        self.value = value

    def scalar_one_or_none(self):
        return self.value

    def scalar(self):
        return self.value


class FakeAsyncSession:
    def __init__(self, project, item_count, parent=None):
        self.project = project
        self.item_count = item_count
        self.parent = parent
        self.execute_count = 0
        self.added = None
        self.committed = False
        self.refreshed = None
        self.lifecycle = []

    async def execute(self, _statement):
        self.execute_count += 1
        if self.execute_count == 1:
            return FakeScalarResult(self.project)
        if self.execute_count == 2:
            return FakeScalarResult(self.item_count)
        return FakeScalarResult(self.parent)

    def add(self, item):
        self.added = item
        self.lifecycle.append("add")

    async def commit(self):
        self.committed = True
        self.lifecycle.append("commit")

    async def refresh(self, item):
        self.refreshed = item
        self.lifecycle.append("refresh")


class WorkItemCreationTests(unittest.TestCase):
    def test_creates_next_project_ticket_key_and_persists_fields(self):
        async def run_test():
            project_id = UUID("11111111-1111-1111-1111-111111111111")
            creator_id = UUID("22222222-2222-2222-2222-222222222222")

            project = type("Project", (), {"key": "PROJ"})()
            db = FakeAsyncSession(project=project, item_count=100)
            schema = WorkItemCreate(
                title="Implement backlog creation",
                description="Create work items from the LLD",
                item_type=WorkItemType.STORY,
                status=WorkItemStatus.TO_DO,
                priority=WorkItemPriority.HIGH,
                story_points=5,
            )

            item = await WorkItemService().create_work_item(
                db=db,
                project_id=project_id,
                schema=schema,
                creator_id=creator_id,
            )

            self.assertEqual(item.ticket_key, "PROJ-101")
            self.assertEqual(item.title, "Implement backlog creation")
            self.assertEqual(item.description, "Create work items from the LLD")
            self.assertEqual(item.item_type, "STORY")
            self.assertEqual(item.status, "TO_DO")
            self.assertEqual(item.priority, "HIGH")
            self.assertEqual(item.story_points, 5)
            self.assertEqual(item.project_id, project_id)
            self.assertEqual(item.reporter_id, creator_id)
            self.assertIs(db.added, item)
            self.assertTrue(db.committed)
            self.assertIs(db.refreshed, item)

        import asyncio

        asyncio.run(run_test())

    def test_creates_item_with_existing_parent(self):
        async def run_test():
            project_id = UUID("11111111-1111-1111-1111-111111111111")
            creator_id = UUID("22222222-2222-2222-2222-222222222222")
            parent_id = UUID("33333333-3333-3333-3333-333333333333")

            project = type("Project", (), {"key": "PROJ"})()
            parent = type("ParentWorkItem", (), {"id": parent_id})()
            db = FakeAsyncSession(
                project=project,
                item_count=4,
                parent=parent,
            )
            schema = WorkItemCreate(
                title="Implement parented task",
                item_type=WorkItemType.TASK,
                status=WorkItemStatus.TO_DO,
                priority=WorkItemPriority.MEDIUM,
                parent_id=parent_id,
            )

            item = await WorkItemService().create_work_item(
                db=db,
                project_id=project_id,
                schema=schema,
                creator_id=creator_id,
            )

            self.assertEqual(item.ticket_key, "PROJ-5")
            self.assertEqual(item.parent_id, parent_id)
            self.assertIs(db.added, item)
            self.assertTrue(db.committed)
            self.assertIs(db.refreshed, item)

        import asyncio

        asyncio.run(run_test())

    def test_rejects_creation_with_missing_parent(self):
        async def run_test():
            project_id = UUID("11111111-1111-1111-1111-111111111111")
            creator_id = UUID("22222222-2222-2222-2222-222222222222")
            missing_parent_id = UUID("44444444-4444-4444-4444-444444444444")

            project = type("Project", (), {"key": "PROJ"})()
            db = FakeAsyncSession(
                project=project,
                item_count=4,
                parent=None,
            )
            schema = WorkItemCreate(
                title="Task with missing parent",
                item_type=WorkItemType.TASK,
                status=WorkItemStatus.TO_DO,
                priority=WorkItemPriority.MEDIUM,
                parent_id=missing_parent_id,
            )

            with self.assertRaises(WorkItemNotFoundException) as context:
                await WorkItemService().create_work_item(
                    db=db,
                    project_id=project_id,
                    schema=schema,
                    creator_id=creator_id,
                )

            self.assertEqual(
                context.exception.details,
                {"work_item_id": str(missing_parent_id)},
            )
            self.assertIsNone(db.added)
            self.assertFalse(db.committed)
            self.assertIsNone(db.refreshed)

        import asyncio

        asyncio.run(run_test())

    def test_rejects_creation_with_missing_project(self):
        async def run_test():
            project_id = UUID("55555555-5555-5555-5555-555555555555")
            creator_id = UUID("22222222-2222-2222-2222-222222222222")
            db = FakeAsyncSession(
                project=None,
                item_count=0,
            )
            schema = WorkItemCreate(
                title="Task in missing project",
                item_type=WorkItemType.TASK,
                status=WorkItemStatus.TO_DO,
                priority=WorkItemPriority.MEDIUM,
            )

            with self.assertRaises(ScrumDomainException) as context:
                await WorkItemService().create_work_item(
                    db=db,
                    project_id=project_id,
                    schema=schema,
                    creator_id=creator_id,
                )

            self.assertIn(str(project_id), str(context.exception))
            self.assertIn("not found", str(context.exception))
            self.assertIsNone(db.added)
            self.assertFalse(db.committed)
            self.assertIsNone(db.refreshed)

        import asyncio

        asyncio.run(run_test())

    def test_persists_commits_refreshes_and_returns_created_item(self):
        async def run_test():
            project_id = UUID("11111111-1111-1111-1111-111111111111")
            creator_id = UUID("22222222-2222-2222-2222-222222222222")
            project = type("Project", (), {"key": "PROJ"})()
            db = FakeAsyncSession(project=project, item_count=7)
            schema = WorkItemCreate(
                title="Persisted work item",
                description="Return it after refresh",
                item_type=WorkItemType.STORY,
                status=WorkItemStatus.TO_DO,
                priority=WorkItemPriority.HIGH,
                story_points=3,
            )

            item = await WorkItemService().create_work_item(
                db=db,
                project_id=project_id,
                schema=schema,
                creator_id=creator_id,
            )

            self.assertEqual(db.lifecycle, ["add", "commit", "refresh"])
            self.assertIs(db.added, item)
            self.assertTrue(db.committed)
            self.assertIs(db.refreshed, item)
            self.assertEqual(item.ticket_key, "PROJ-8")

        import asyncio

        asyncio.run(run_test())
