"""FastAPI application factory for the Document Portal API.

This module handles application instantiation, middleware configuration,
static file mounting, template setup, and router registration.
"""

from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.dependencies import initialize_dependencies
from api.exception_handlers import register_exception_handlers
from api.routers import analyze, chat, compare, health
from logger import configure_logging

BASE_DIR = Path(__file__).resolve().parent.parent


def create_app() -> FastAPI:
    """Create and configure the FastAPI application.

    Returns:
        A fully configured FastAPI application instance.
    """
    load_dotenv()
    configure_logging()
    initialize_dependencies()

    app = FastAPI(
        title="Document Portal API",
        description="API for document analysis, comparison, and RAG-based conversational chat over uploaded documents.",
        version="0.2.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

    app.include_router(health.router)
    app.include_router(analyze.router, prefix="/analyze", tags=["analyze"])
    app.include_router(compare.router, prefix="/compare", tags=["compare"])
    app.include_router(chat.router, prefix="/chat", tags=["chat"])

    register_exception_handlers(app)

    return app


app = create_app()
