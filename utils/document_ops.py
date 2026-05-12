"""Document operations utility module.

Provides document loading, text concatenation, and FastAPI file adapters.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, List

import fitz
from fastapi import UploadFile
from langchain.schema import Document
from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader, TextLoader

from exception.custom_exception import DocumentPortalException
from utils.file_io import SUPPORTED_EXTENSIONS


def load_documents(paths: Iterable[Path]) -> List[Document]:
    """Load documents using appropriate loader based on file extension.

    Args:
        paths: Iterable of file paths to load.

    Returns:
        List of loaded LangChain Document objects.

    Raises:
        DocumentPortalException: If document loading fails.
    """
    docs: List[Document] = []
    try:
        for p in paths:
            ext = p.suffix.lower()
            if ext == ".pdf":
                loader = PyPDFLoader(str(p))
            elif ext == ".docx":
                loader = Docx2txtLoader(str(p))
            elif ext == ".txt":
                loader = TextLoader(str(p), encoding="utf-8")
            else:
                continue
            docs.extend(loader.load())
        return docs
    except Exception as e:
        raise DocumentPortalException("Error loading documents", cause=e) from e


def concat_for_analysis(docs: List[Document]) -> str:
    """Concatenate documents into a single text for analysis.

    Args:
        docs: List of Document objects.

    Returns:
        Concatenated text with source annotations.
    """
    parts = []
    for d in docs:
        src = d.metadata.get("source") or d.metadata.get("file_path") or "unknown"
        parts.append(f"\n--- SOURCE: {src} ---\n{d.page_content}")
    return "\n".join(parts)


def concat_for_comparison(ref_docs: List[Document], act_docs: List[Document]) -> str:
    """Concatenate reference and actual documents for comparison.

    Args:
        ref_docs: Reference document list.
        act_docs: Actual document list.

    Returns:
        Combined text with reference/actual sections marked.
    """
    left = concat_for_analysis(ref_docs)
    right = concat_for_analysis(act_docs)
    return f"<<REFERENCE_DOCUMENTS>>\n{left}\n\n<<ACTUAL_DOCUMENTS>>\n{right}"


def read_pdf_text(file_adapter: Any) -> str:
    """Read PDF text from a file adapter using PyMuPDF.

    Args:
        file_adapter: A FastAPIFileAdapter or similar object with .name and .getbuffer().

    Returns:
        Extracted text from all pages of the PDF.

    Raises:
        DocumentPortalException: If PDF reading fails.
    """
    try:
        data = file_adapter.getbuffer()
        text_chunks = []
        with fitz.open(stream=data, filetype="pdf") as doc:
            for page_num in range(doc.page_count):
                page = doc.load_page(page_num)
                text_chunks.append(f"\n--- Page {page_num + 1} ---\n{page.get_text()}")
        return "\n".join(text_chunks)
    except Exception as e:
        raise DocumentPortalException(
            f"Failed to read PDF: {getattr(file_adapter, 'name', 'unknown')}", cause=e
        ) from e


# Keep backward compatibility
def read_pdf_via_handler(adapter: Any, path: str | None = None) -> str:
    """Read PDF text from a file adapter.

    Args:
        adapter: A FastAPIFileAdapter or similar object.
        path: Unused, kept for backward compatibility.

    Returns:
        Extracted text from the PDF.
    """
    return read_pdf_text(adapter)


class FastAPIFileAdapter:
    """Adapt FastAPI UploadFile to a .name + .getbuffer() interface.

    Args:
        uf: The FastAPI UploadFile instance.
    """

    def __init__(self, uf: UploadFile):
        self._uf = uf
        self.name = uf.filename or "unknown"

    def getbuffer(self) -> bytes:
        """Read and return the file content as bytes."""
        self._uf.file.seek(0)
        return self._uf.file.read()

    def read(self) -> bytes:
        """Read and return the file content as bytes."""
        self._uf.file.seek(0)
        return self._uf.file.read()
