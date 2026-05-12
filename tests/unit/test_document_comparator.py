"""Unit tests for DocumentComparatorLLM service."""

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from exception.custom_exception import DocumentPortalException


class TestDocumentComparatorLLM:
    def test_compare_documents_returns_dataframe(self, mock_model_loader):
        with patch("src.document_compare.document_comparator.PROMPT_REGISTRY", {"document_comparison": MagicMock()}):
            with patch("src.document_compare.document_comparator.JsonOutputParser") as mock_parser_cls:
                with patch("src.document_compare.document_comparator.OutputFixingParser"):
                    mock_parser = MagicMock()
                    mock_parser_cls.return_value = mock_parser
                    mock_parser.get_format_instructions.return_value = "format"

                    with patch("src.document_compare.document_comparator.DocumentComparatorLLM.__init__", return_value=None):
                        from src.document_compare.document_comparator import DocumentComparatorLLM
                        comp = DocumentComparatorLLM.__new__(DocumentComparatorLLM)
                        comp.log = None
                        comp.llm = mock_model_loader.load_llm.return_value
                        comp.parser = mock_parser
                        comp.chain = MagicMock()
                        comp.chain.invoke.return_value = [{"page": "1", "changes": "Title changed"}]

                        result = comp.compare_documents("combined text")
                        assert isinstance(result, pd.DataFrame)
                        assert len(result) == 1
                        assert "page" in result.columns

    def test_format_response_creates_dataframe(self):
        with patch("src.document_compare.document_comparator.DocumentComparatorLLM.__init__", return_value=None):
            from src.document_compare.document_comparator import DocumentComparatorLLM
            comp = DocumentComparatorLLM.__new__(DocumentComparatorLLM)
            comp.log = None
            data = [{"page": "1", "changes": "A"}, {"page": "2", "changes": "B"}]
            df = comp._format_response(data)
            assert len(df) == 2
