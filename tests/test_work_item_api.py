import unittest
from unittest.mock import AsyncMock, patch
from uuid import UUID

from fastapi.routing import APIRoute

from app.api.v1.work_items import router
from app.models.work_item import WorkItemModel
from app.schemas.work_item import (
    WorkItemCreate,
    WorkItemPriority,
    WorkItemResponse,
    WorkItemStatus,
    WorkItemStatusUpdate,
    WorkItemType,
)


class WorkItemApiWiringTests(unittest.IsolatedAsyncioTestCase):
    async def test_create_endpoint_delegates_to_service_and_returns_created_item(
        self,
    ) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        current_user_id = UUID("22222222-2222-2222-2222-222222222222")
        db = object()
        schema = WorkItemCreate(
            title="Create through the project API",
            item_type=WorkItemType.STORY,
            status=WorkItemStatus.TO_DO,
            priority=WorkItemPriority.HIGH,
        )
        created_item = WorkItemModel(
            id=UUID("33333333-3333-3333-3333-333333333333"),
            ticket_key="PROJ-1",
            title=schema.title,
            description=schema.description,
            item_type=schema.item_type.value,
            status=schema.status.value,
            priority=schema.priority.value,
            story_points=schema.story_points,
            project_id=project_id,
            sprint_id=None,
            assignee_id=None,
            parent_id=None,
            reporter_id=current_user_id,
            position=0,
        )
        create_route = next(
            route
            for route in router.routes
            if isinstance(route, APIRoute)
            and route.path == "/projects/{project_id}/work-items"
            and "POST" in route.methods
        )

        with patch(
            "app.api.v1.work_items.work_item_service.create_work_item",
            new_callable=AsyncMock,
            return_value=created_item,
        ) as create_work_item:
            response = await create_route.endpoint(
                project_id=project_id,
                schema=schema,
                db=db,
                current_user_id=current_user_id,
            )

        create_work_item.assert_awaited_once_with(
            db=db,
            project_id=project_id,
            schema=schema,
            creator_id=current_user_id,
        )
        self.assertIs(response, created_item)
        self.assertEqual(create_route.status_code, 201)
        self.assertIs(create_route.response_model, WorkItemResponse)
        response_payload = WorkItemResponse.model_validate(response)
        self.assertEqual(response_payload.ticket_key, "PROJ-1")
        self.assertEqual(response_payload.reporter_id, current_user_id)

    async def test_transition_endpoint_delegates_to_service_and_returns_updated_item(
        self,
    ) -> None:
        project_id = UUID("11111111-1111-1111-1111-111111111111")
        item_id = UUID("33333333-3333-3333-3333-333333333333")
        current_user_id = UUID("22222222-2222-2222-2222-222222222222")
        db = object()
        schema = WorkItemStatusUpdate(status=WorkItemStatus.DONE)
        updated_item = WorkItemModel(
            id=item_id,
            ticket_key="PROJ-1",
            title="Transition through the project API",
            description=None,
            item_type=WorkItemType.STORY.value,
            status=WorkItemStatus.DONE.value,
            priority=WorkItemPriority.HIGH.value,
            story_points=5,
            project_id=project_id,
            sprint_id=None,
            assignee_id=None,
            parent_id=None,
            reporter_id=current_user_id,
            position=0,
        )
        transition_route = next(
            route
            for route in router.routes
            if isinstance(route, APIRoute)
            and route.path
            == "/projects/{project_id}/work-items/{item_id}/status"
            and "PATCH" in route.methods
        )

        with patch(
            "app.api.v1.work_items.work_item_service.transition_status",
            new_callable=AsyncMock,
            return_value=updated_item,
        ) as transition_status:
            response = await transition_route.endpoint(
                project_id=project_id,
                item_id=item_id,
                schema=schema,
                db=db,
                current_user_id=current_user_id,
            )

        transition_status.assert_awaited_once_with(
            db=db,
            item_id=item_id,
            target_status=WorkItemStatus.DONE.value,
            current_user_id=current_user_id,
        )
        self.assertIs(response, updated_item)
        self.assertIs(transition_route.response_model, WorkItemResponse)
        response_payload = WorkItemResponse.model_validate(response)
        self.assertEqual(response_payload.id, item_id)
        self.assertEqual(response_payload.status, WorkItemStatus.DONE)
