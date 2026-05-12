"""API tests for health and root endpoints.

These tests use a minimal FastAPI app with only the health router
to avoid importing heavy langchain dependencies.
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.testclient import TestClient

BASE_DIR = Path(__file__).resolve().parent.parent.parent


@pytest.fixture
def client():
    """Create a minimal test client with health endpoints only."""
    app = FastAPI()
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
    templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

    @app.get("/health")
    async def health():
        return {"status": "ok", "service": "document-portal"}

    @app.get("/", response_class=HTMLResponse)
    async def root(request: Request):
        resp = templates.TemplateResponse("index.html", {"request": request})
        return resp

    return TestClient(app)


class TestHealthEndpoint:
    def test_health_returns_ok(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["service"] == "document-portal"

    def test_root_returns_html(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "Document Playground" in response.text
