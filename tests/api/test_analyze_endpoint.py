"""API tests for analyze endpoint."""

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


class TestAnalyzeEndpoint:
    def test_analyze_success(self, client, mock_model_loader):
        mock_result = {
            "summary": ["Test summary"],
            "title": "Test",
            "author": "Author",
            "date_created": "2024-01-01",
            "last_modified_date": "2024-01-02",
            "publisher": "Pub",
            "language": "English",
            "page_count": 5,
            "sentiment_tone": "Neutral",
        }
        with patch("api.routers.analyze.DocumentAnalyzer") as mock_cls:
            mock_analyzer = MagicMock()
            mock_analyzer.analyze_document.return_value = mock_result
            mock_cls.return_value = mock_analyzer

            with patch("api.routers.analyze.read_pdf_via_handler", return_value="text"):
                pdf_content = b"%PDF-1.4 test"
                response = client.post(
                    "/analyze",
                    files={"file": ("test.pdf", io.BytesIO(pdf_content), "application/pdf")},
                )
                assert response.status_code == 200
                data = response.json()
                assert data["title"] == "Test"

    def test_analyze_no_file_returns_422(self, client):
        response = client.post("/analyze")
        assert response.status_code == 422
