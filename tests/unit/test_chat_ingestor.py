"""Unit tests for ChatIngestor service."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from exception.custom_exception import DocumentPortalException


class TestChatIngestor:
    def test_init_creates_directories(self, temp_dir, mock_model_loader):
        from src.document_ingestion.data_ingestion import ChatIngestor

        ci = ChatIngestor(
            model_loader=mock_model_loader,
            temp_base=str(temp_dir / "data"),
            faiss_base=str(temp_dir / "faiss"),
            use_session_dirs=True,
        )
        assert ci.session_id is not None
        assert ci.temp_dir.exists()
        assert ci.faiss_dir.exists()

    def test_init_with_custom_session_id(self, temp_dir, mock_model_loader):
        from src.document_ingestion.data_ingestion import ChatIngestor

        ci = ChatIngestor(
            model_loader=mock_model_loader,
            temp_base=str(temp_dir / "data"),
            faiss_base=str(temp_dir / "faiss"),
            session_id="custom-session",
        )
        assert ci.session_id == "custom-session"

    def test_build_retriever_raises_on_no_docs(self, temp_dir, mock_model_loader):
        from src.document_ingestion.data_ingestion import ChatIngestor

        ci = ChatIngestor(
            model_loader=mock_model_loader,
            temp_base=str(temp_dir / "data"),
            faiss_base=str(temp_dir / "faiss"),
        )

        mock_file = MagicMock()
        mock_file.name = "test.xyz"
        mock_file.read.return_value = b"content"

        with pytest.raises(DocumentPortalException, match="Failed to build retriever"):
            ci.build_retriever([mock_file])
