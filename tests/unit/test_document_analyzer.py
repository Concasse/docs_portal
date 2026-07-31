"""Unit tests for DocumentAnalyzer service."""

from unittest.mock import MagicMock, patch

import pytest

from exception.custom_exception import DocumentPortalException


class TestDocumentAnalyzer:
    def test_analyze_document_returns_dict(self, mock_model_loader):
        mock_llm = mock_model_loader.load_llm.return_value
        mock_llm.__or__ = MagicMock(return_value=mock_llm)

        with patch("src.document_analyzer.data_analysis.PROMPT_REGISTRY", {"document_analysis": MagicMock()}):
            with patch("src.document_analyzer.data_analysis.JsonOutputParser") as mock_parser_cls:
                with patch("src.document_analyzer.data_analysis.OutputFixingParser") as mock_fixing:
                    mock_parser = MagicMock()
                    mock_parser_cls.return_value = mock_parser
                    mock_parser.get_format_instructions.return_value = "format"

                    mock_fixing_inst = MagicMock()
                    mock_fixing.from_llm.return_value = mock_fixing_inst

                    chain_mock = MagicMock()
                    chain_mock.invoke.return_value = {"title": "Test", "summary": ["test"]}

                    with patch("src.document_analyzer.data_analysis.DocumentAnalyzer.__init__", return_value=None):
                        from src.document_analyzer.data_analysis import DocumentAnalyzer
                        analyzer = DocumentAnalyzer.__new__(DocumentAnalyzer)
                        analyzer.log = None
                        analyzer.llm = mock_llm
                        analyzer.parser = mock_parser
                        analyzer.fixing_parser = mock_fixing_inst
                        analyzer.prompt = MagicMock()
                        analyzer.prompt.__or__ = MagicMock(return_value=chain_mock)

                        result = analyzer.analyze_document("test document text")
                        assert isinstance(result, dict)

    def test_analyze_document_raises_on_error(self, mock_model_loader):
        with patch("src.document_analyzer.data_analysis.DocumentAnalyzer.__init__", return_value=None):
            from src.document_analyzer.data_analysis import DocumentAnalyzer
            analyzer = DocumentAnalyzer.__new__(DocumentAnalyzer)
            analyzer.log = None
            analyzer.llm = MagicMock()
            analyzer.parser = MagicMock()
            analyzer.fixing_parser = MagicMock()
            analyzer.prompt = MagicMock()

            chain_mock = MagicMock()
            chain_mock.invoke.side_effect = RuntimeError("LLM failed")
            analyzer.prompt.__or__ = MagicMock(return_value=chain_mock)

            with pytest.raises(DocumentPortalException, match="Metadata extraction failed"):
                analyzer.analyze_document("text")
