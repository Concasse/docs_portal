"""Centralized exception handlers for the FastAPI application.

Registers global exception handlers that produce consistent JSON error
responses for DocumentPortalException, ValueError, and unhandled exceptions.
"""

import traceback
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from exception.custom_exception import DocumentPortalException
from logger import get_logger

log = get_logger("exception_handler")


def register_exception_handlers(app: FastAPI) -> None:
    """Register all global exception handlers on the FastAPI app.

    Args:
        app: The FastAPI application instance.
    """

    @app.exception_handler(DocumentPortalException)
    async def portal_exception_handler(
        request: Request, exc: DocumentPortalException
    ) -> JSONResponse:
        log.error(
            "DocumentPortalException",
            detail=exc.error_message,
            path=str(request.url),
            traceback=traceback.format_exc(),
        )
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error_type": "DocumentPortalException",
                "detail": exc.error_message,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(
        request: Request, exc: ValueError
    ) -> JSONResponse:
        log.warning(
            "ValueError",
            detail=str(exc),
            path=str(request.url),
            traceback=traceback.format_exc(),
        )
        return JSONResponse(
            status_code=400,
            content={
                "success": False,
                "error_type": "ValueError",
                "detail": str(exc),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        log.error(
            "Unhandled exception",
            error_type=type(exc).__name__,
            detail=str(exc),
            path=str(request.url),
            traceback=traceback.format_exc(),
        )
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error_type": type(exc).__name__,
                "detail": str(exc),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )
