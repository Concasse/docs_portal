"""Unit tests for utils/file_io.py."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from utils.file_io import SUPPORTED_EXTENSIONS, generate_session_id, save_uploaded_files


class TestGenerateSessionId:
    def test_returns_string_with_prefix(self):
        sid = generate_session_id("test")
        assert sid.startswith("test_")

    def test_default_prefix_is_session(self):
        sid = generate_session_id()
        assert sid.startswith("session_")

    def test_unique_ids(self):
        ids = {generate_session_id() for _ in range(10)}
        assert len(ids) == 10


class TestSaveUploadedFiles:
    def test_saves_pdf_file(self, temp_dir):
        mock_file = MagicMock()
        mock_file.name = "test.pdf"
        mock_file.read.return_value = b"%PDF-1.4 test content"

        paths = save_uploaded_files([mock_file], temp_dir)
        assert len(paths) == 1
        assert paths[0].suffix == ".pdf"
        assert paths[0].read_bytes() == b"%PDF-1.4 test content"

    def test_skips_unsupported_extension(self, temp_dir):
        mock_file = MagicMock()
        mock_file.name = "test.jpg"
        mock_file.read.return_value = b"image data"

        paths = save_uploaded_files([mock_file], temp_dir)
        assert len(paths) == 0

    def test_saves_multiple_files(self, temp_dir):
        files = []
        for ext in [".pdf", ".docx", ".txt"]:
            f = MagicMock()
            f.name = f"doc{ext}"
            f.read.return_value = b"content"
            files.append(f)

        paths = save_uploaded_files(files, temp_dir)
        assert len(paths) == 3


class TestSupportedExtensions:
    def test_contains_pdf(self):
        assert ".pdf" in SUPPORTED_EXTENSIONS

    def test_contains_docx(self):
        assert ".docx" in SUPPORTED_EXTENSIONS

    def test_contains_txt(self):
        assert ".txt" in SUPPORTED_EXTENSIONS
