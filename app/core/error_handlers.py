from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    InvalidStateTransitionException,
    PermissionDeniedException,
    ScrumDomainException,
    SprintStateConflictException,
    WorkItemNotFoundException,
)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(WorkItemNotFoundException)
    async def work_item_not_found_handler(
        _request: Request, exc: WorkItemNotFoundException
    ) -> JSONResponse:
        del _request
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={
                "error": "NOT_FOUND",
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(InvalidStateTransitionException)
    async def invalid_transition_handler(
        _request: Request, exc: InvalidStateTransitionException
    ) -> JSONResponse:
        del _request
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": "INVALID_STATE_TRANSITION",
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(SprintStateConflictException)
    async def sprint_conflict_handler(
        _request: Request, exc: SprintStateConflictException
    ) -> JSONResponse:
        del _request
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "error": "SPRINT_STATE_CONFLICT",
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(PermissionDeniedException)
    async def permission_denied_handler(
        _request: Request, exc: PermissionDeniedException
    ) -> JSONResponse:
        del _request
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={
                "error": "PERMISSION_DENIED",
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(ScrumDomainException)
    async def generic_domain_exception_handler(
        _request: Request, exc: ScrumDomainException
    ) -> JSONResponse:
        del _request
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": "DOMAIN_ERROR",
                "message": exc.message,
                "details": exc.details,
            },
        )
