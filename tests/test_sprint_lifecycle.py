import unittest
from datetime import date
from uuid import UUID

from app.core.exceptions import SprintStateConflictException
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


class SprintQueryResult:
    def __init__(self, value):
        self.value = value

    def scalar_one_or_none(self):
        return self.value


class SprintStartAsyncSession:
    def __init__(self, active_sprint, target_sprint):
        self.results = [active_sprint, target_sprint]
        self.execute_count = 0
        self.committed = False
        self.refreshed = None

    async def execute(self, _statement):
        result = SprintQueryResult(self.results[self.execute_count])
        self.execute_count += 1
        return result

    async def commit(self):
        self.committed = True

    async def refresh(self, sprint):
        self.refreshed = sprint


class SprintCompleteAsyncSession:
    def __init__(self, sprint):
        self.sprint = sprint
        self.statements = []
        self.committed = False
        self.refreshed = None

    async def execute(self, statement):
        self.statements.append(statement)
        if len(self.statements) == 1:
            return SprintQueryResult(self.sprint)
        return None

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

    def test_starts_planned_sprint_when_project_has_no_active_sprint(self) -> None:
        async def run_test():
            project_id = UUID("11111111-1111-1111-1111-111111111111")
            sprint_id = UUID("22222222-2222-2222-2222-222222222222")
            target_sprint = type(
                "Sprint",
                (),
                {"id": sprint_id, "project_id": project_id, "status": "PLANNED"},
            )()
            db = SprintStartAsyncSession(
                active_sprint=None,
                target_sprint=target_sprint,
            )

            sprint = await SprintService().start_sprint(
                db=db,
                sprint_id=sprint_id,
                project_id=project_id,
            )

            self.assertEqual(db.execute_count, 2)
            self.assertEqual(sprint.status, "ACTIVE")
            self.assertTrue(db.committed)
            self.assertIs(db.refreshed, target_sprint)
            self.assertIs(sprint, target_sprint)

        import asyncio

        asyncio.run(run_test())

    def test_rejects_start_when_project_already_has_active_sprint(self) -> None:
        async def run_test():
            project_id = UUID("11111111-1111-1111-1111-111111111111")
            sprint_id = UUID("22222222-2222-2222-2222-222222222222")
            active_sprint = type(
                "Sprint",
                (),
                {"status": "ACTIVE", "project_id": project_id},
            )()
            db = SprintStartAsyncSession(
                active_sprint=active_sprint,
                target_sprint=None,
            )

            with self.assertRaises(SprintStateConflictException) as context:
                await SprintService().start_sprint(
                    db=db,
                    sprint_id=sprint_id,
                    project_id=project_id,
                )

            self.assertIn("another sprint is currently ACTIVE", str(context.exception))
            self.assertEqual(
                context.exception.details,
                {"sprint_id": str(sprint_id)},
            )
            self.assertEqual(db.execute_count, 1)
            self.assertFalse(db.committed)
            self.assertIsNone(db.refreshed)

        import asyncio

        asyncio.run(run_test())

    def test_rejects_start_when_target_sprint_is_not_planned(self) -> None:
        async def run_test():
            project_id = UUID("11111111-1111-1111-1111-111111111111")
            sprint_id = UUID("33333333-3333-3333-3333-333333333333")
            target_sprint = type(
                "Sprint",
                (),
                {"id": sprint_id, "project_id": project_id, "status": "COMPLETED"},
            )()
            db = SprintStartAsyncSession(
                active_sprint=None,
                target_sprint=target_sprint,
            )

            with self.assertRaises(SprintStateConflictException) as context:
                await SprintService().start_sprint(
                    db=db,
                    sprint_id=sprint_id,
                    project_id=project_id,
                )

            self.assertIn("Current status: 'COMPLETED'", str(context.exception))
            self.assertEqual(
                context.exception.details,
                {"sprint_id": str(sprint_id)},
            )
            self.assertEqual(db.execute_count, 2)
            self.assertFalse(db.committed)
            self.assertIsNone(db.refreshed)

        import asyncio

        asyncio.run(run_test())

    def test_completes_sprint_and_returns_unfinished_items_to_backlog(self) -> None:
        async def run_test():
            sprint_id = UUID("44444444-4444-4444-4444-444444444444")
            sprint = type(
                "Sprint",
                (),
                {"id": sprint_id, "status": "ACTIVE"},
            )()
            db = SprintCompleteAsyncSession(sprint)

            completed = await SprintService().complete_sprint(
                db=db,
                sprint_id=sprint_id,
            )

            self.assertEqual(len(db.statements), 2)
            rollover_params = db.statements[1].compile().params
            self.assertIn(None, rollover_params.values())
            self.assertEqual(completed.status, "COMPLETED")
            self.assertTrue(db.committed)
            self.assertIs(db.refreshed, sprint)
            self.assertIs(completed, sprint)

        import asyncio

        asyncio.run(run_test())

    def test_rolls_unfinished_items_into_target_sprint(self) -> None:
        async def run_test():
            sprint_id = UUID("44444444-4444-4444-4444-444444444444")
            target_sprint_id = UUID("55555555-5555-5555-5555-555555555555")
            sprint = type(
                "Sprint",
                (),
                {"id": sprint_id, "status": "ACTIVE"},
            )()
            db = SprintCompleteAsyncSession(sprint)

            completed = await SprintService().complete_sprint(
                db=db,
                sprint_id=sprint_id,
                target_sprint_id=target_sprint_id,
            )

            self.assertEqual(len(db.statements), 2)
            rollover_params = db.statements[1].compile().params
            self.assertIn(target_sprint_id, rollover_params.values())
            self.assertEqual(completed.status, "COMPLETED")
            self.assertTrue(db.committed)
            self.assertIs(db.refreshed, sprint)

        import asyncio

        asyncio.run(run_test())

    def test_rollover_update_excludes_completed_work_items(self) -> None:
        async def run_test():
            sprint_id = UUID("44444444-4444-4444-4444-444444444444")
            target_sprint_id = UUID("55555555-5555-5555-5555-555555555555")
            sprint = type(
                "Sprint",
                (),
                {"id": sprint_id, "status": "ACTIVE"},
            )()
            db = SprintCompleteAsyncSession(sprint)

            await SprintService().complete_sprint(
                db=db,
                sprint_id=sprint_id,
                target_sprint_id=target_sprint_id,
            )

            rollover_statement = db.statements[1]
            compiled = rollover_statement.compile()

            self.assertIn("work_items.status !=", str(compiled))
            self.assertIn("DONE", compiled.params.values())
            self.assertIn(sprint_id, compiled.params.values())
            self.assertIn(target_sprint_id, compiled.params.values())

        import asyncio

        asyncio.run(run_test())

    def test_rejects_completion_when_sprint_is_missing_or_not_active(self) -> None:
        async def run_test():
            sprint_id = UUID("44444444-4444-4444-4444-444444444444")
            non_active_sprint = type(
                "Sprint",
                (),
                {"id": sprint_id, "status": "PLANNED"},
            )()

            for sprint in (None, non_active_sprint):
                with self.subTest(sprint=sprint):
                    db = SprintCompleteAsyncSession(sprint)

                    with self.assertRaises(
                        SprintStateConflictException
                    ) as context:
                        await SprintService().complete_sprint(
                            db=db,
                            sprint_id=sprint_id,
                        )

                    self.assertIn(
                        "Only ACTIVE sprints can be completed",
                        str(context.exception),
                    )
                    self.assertEqual(
                        context.exception.details,
                        {"sprint_id": str(sprint_id)},
                    )
                    self.assertEqual(len(db.statements), 1)
                    self.assertFalse(db.committed)
                    self.assertIsNone(db.refreshed)

        import asyncio

        asyncio.run(run_test())
