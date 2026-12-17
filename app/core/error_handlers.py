from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core.exceptions import WorkItemNotFoundException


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
