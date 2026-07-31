"""Unit tests for ConversationalRAG service."""

from unittest.mock import MagicMock, patch

import pytest

from exception.custom_exception import DocumentPortalException


class TestConversationalRAG:
    def test_invoke_returns_answer(self):
        with patch("src.document_chat.retrieval.ConversationalRAG.__init__", return_value=None):
            from src.document_chat.retrieval import ConversationalRAG
            rag = ConversationalRAG.__new__(ConversationalRAG)
            rag.log = None
            rag.session_id = "test"
            rag.chain = MagicMock()
            rag.chain.invoke.return_value = "The answer is 42."

            result = rag.invoke("What is the answer?", chat_history=[])
            assert result == "The answer is 42."

    def test_invoke_raises_when_chain_not_initialized(self):
        with patch("src.document_chat.retrieval.ConversationalRAG.__init__", return_value=None):
            from src.document_chat.retrieval import ConversationalRAG
            rag = ConversationalRAG.__new__(ConversationalRAG)
            rag.log = None
            rag.chain = None

            with pytest.raises(DocumentPortalException, match="RAG chain not initialized"):
                rag.invoke("question")

    def test_invoke_returns_default_when_empty(self):
        with patch("src.document_chat.retrieval.ConversationalRAG.__init__", return_value=None):
            from src.document_chat.retrieval import ConversationalRAG
            rag = ConversationalRAG.__new__(ConversationalRAG)
            rag.log = None
            rag.session_id = "test"
            rag.chain = MagicMock()
            rag.chain.invoke.return_value = ""

            result = rag.invoke("question")
            assert result == "No answer generated."
