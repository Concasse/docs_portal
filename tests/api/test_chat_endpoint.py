"""API tests for chat endpoints."""

import io
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(mock_model_loader):
    """Create a test client with mocked dependencies."""
    with patch("api.main.initialize_dependencies"):
        with patch("api.main.configure_logging"):
            from api.main import create_app
            app = create_app()

            from api.dependencies import get_model_loader
            app.dependency_overrides[get_model_loader] = lambda: mock_model_loader
            return TestClient(app)


class TestChatIndexEndpoint:
    def test_index_success(self, client):
        with patch("api.routers.chat.ChatIngestor") as mock_cls:
            mock_ci = MagicMock()
            mock_ci.session_id = "session_test"
            mock_ci.build_retriever.return_value = MagicMock()
            mock_cls.return_value = mock_ci

            pdf = b"%PDF-1.4 test"
            response = client.post(
                "/chat/index",
                files={"files": ("doc.pdf", io.BytesIO(pdf), "application/pdf")},
                data={"k": "5", "chunk_size": "1000", "chunk_overlap": "200", "use_session_dirs": "true"},
            )
            assert response.status_code == 200
            data = response.json()
            assert data["session_id"] == "session_test"

    def test_index_no_files_returns_422(self, client):
        response = client.post("/chat/index")
        assert response.status_code == 422


class TestChatQueryEndpoint:
    def test_query_missing_session_returns_400(self, client):
        response = client.post(
            "/chat/query",
            data={"question": "test?", "use_session_dirs": "true"},
        )
        assert response.status_code == 400

    def test_query_nonexistent_index_returns_404(self, client):
        response = client.post(
            "/chat/query",
            data={
                "question": "test?",
                "session_id": "nonexistent_session",
                "use_session_dirs": "true",
                "k": "5",
            },
        )
        assert response.status_code == 404
