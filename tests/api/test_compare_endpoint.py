"""API tests for compare endpoint."""

import io
from unittest.mock import MagicMock, patch

import pandas as pd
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


class TestCompareEndpoint:
    def test_compare_success(self, client):
        with patch("api.routers.compare._save_and_combine") as mock_combine:
            mock_combine.return_value = ("combined text", "session_123")
            with patch("api.routers.compare.DocumentComparatorLLM") as mock_cls:
                mock_comp = MagicMock()
                mock_comp.compare_documents.return_value = pd.DataFrame(
                    [{"page": "1", "changes": "Title changed"}]
                )
                mock_cls.return_value = mock_comp

                pdf = b"%PDF-1.4 test"
                response = client.post(
                    "/compare",
                    files={
                        "reference": ("ref.pdf", io.BytesIO(pdf), "application/pdf"),
                        "actual": ("act.pdf", io.BytesIO(pdf), "application/pdf"),
                    },
                )
                assert response.status_code == 200
                data = response.json()
                assert "rows" in data
                assert data["session_id"] == "session_123"

    def test_compare_missing_file_returns_422(self, client):
        pdf = b"%PDF-1.4 test"
        response = client.post(
            "/compare",
            files={"reference": ("ref.pdf", io.BytesIO(pdf), "application/pdf")},
        )
        assert response.status_code == 422
