"""Health check and UI serving router."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pathlib import Path

from api.models.responses import HealthResponse

BASE_DIR = Path(__file__).resolve().parent.parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

router = APIRouter()


@router.get(
    "/",
    response_class=HTMLResponse,
    summary="Serve the main UI page",
    description="Returns the main HTML interface for the document portal application.",
)
async def serve_ui(request: Request) -> HTMLResponse:
    resp = templates.TemplateResponse("index.html", {"request": request})
    resp.headers["Cache-Control"] = "no-store"
    return resp


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check endpoint",
    description="Returns service health status for monitoring and load balancers.",
    responses={
        200: {"description": "Service is healthy and ready to accept requests"},
    },
)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", service="document-portal")
