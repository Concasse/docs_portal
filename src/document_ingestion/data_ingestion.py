"""Document ingestion module — FAISS index management and chat document ingestion.

This module provides FAISSManager for vector store operations and ChatIngestor
for building RAG retrieval pipelines from uploaded documents.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from langchain.schema import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS

from exception.custom_exception import DocumentPortalException
from utils.document_ops import load_documents
from utils.file_io import SUPPORTED_EXTENSIONS, generate_session_id, save_uploaded_files
from utils.model_loader import ModelLoader


class FAISSManager:
    """Manages FAISS vector store creation, loading, and idempotent document addition.

    Args:
        index_dir: Directory path for the FAISS index files.
        model_loader: ModelLoader instance for loading embedding models.
    """

    def __init__(self, index_dir: Path, model_loader: ModelLoader):
        self.index_dir = Path(index_dir)
        self.index_dir.mkdir(parents=True, exist_ok=True)

        self.meta_path = self.index_dir / "ingested_meta.json"
        self._meta: Dict[str, Any] = {"rows": {}}

        if self.meta_path.exists():
            try:
                self._meta = json.loads(self.meta_path.read_text(encoding="utf-8")) or {"rows": {}}
            except Exception:
                self._meta = {"rows": {}}

        self.emb = model_loader.load_embedding_model()
        self.vs: Optional[FAISS] = None

    def _exists(self) -> bool:
        return (self.index_dir / "index.faiss").exists() and (self.index_dir / "index.pkl").exists()

    @staticmethod
    def _fingerprint(text: str, md: Dict[str, Any]) -> str:
        src = md.get("source") or md.get("file_path")
        rid = md.get("row_id")
        if src is not None:
            return f"{src}::{'' if rid is None else rid}"
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def _save_meta(self) -> None:
        self.meta_path.write_text(
            json.dumps(self._meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def add_documents(self, docs: List[Document]) -> int:
        """Add documents to the vector store idempotently.

        Args:
            docs: List of LangChain Document objects to add.

        Returns:
            Number of new documents actually added.

        Raises:
            RuntimeError: If load_or_create() has not been called first.
        """
        if self.vs is None:
            raise RuntimeError("Call load_or_create() before add_documents()")

        new_docs: List[Document] = []
        for d in docs:
            key = self._fingerprint(d.page_content, d.metadata or {})
            if key in self._meta["rows"]:
                continue
            self._meta["rows"][key] = True
            new_docs.append(d)

        if new_docs:
            self.vs.add_documents(new_docs)
            self.vs.save_local(str(self.index_dir))
            self._save_meta()

        return len(new_docs)

    def load_or_create(
        self,
        texts: Optional[List[str]] = None,
        metadatas: Optional[List[dict]] = None,
    ) -> FAISS:
        """Load existing FAISS index or create a new one.

        Args:
            texts: Text content for creating a new index.
            metadatas: Metadata dicts corresponding to texts.

        Returns:
            The FAISS vector store instance.

        Raises:
            DocumentPortalException: If no index exists and no texts provided.
        """
        if self._exists():
            self.vs = FAISS.load_local(
                str(self.index_dir),
                embeddings=self.emb,
                allow_dangerous_deserialization=True,
            )
            return self.vs

        if not texts:
            raise DocumentPortalException("No existing FAISS index and no data to create one")

        self.vs = FAISS.from_texts(texts=texts, embedding=self.emb, metadatas=metadatas or [])
        self.vs.save_local(str(self.index_dir))
        return self.vs


class ChatIngestor:
    """Ingests documents and builds a FAISS-backed retriever for RAG chat.

    Args:
        model_loader: ModelLoader instance for embedding models.
        temp_base: Base directory for temporary uploaded files.
        faiss_base: Base directory for FAISS index storage.
        use_session_dirs: Whether to use session-based subdirectories.
        session_id: Optional explicit session ID. Generated if not provided.
        logger: Optional structlog logger instance.
    """

    def __init__(
        self,
        model_loader: ModelLoader,
        temp_base: str = "data",
        faiss_base: str = "faiss_index",
        use_session_dirs: bool = True,
        session_id: Optional[str] = None,
        logger: Any = None,
    ):
        self.log = logger
        self.model_loader = model_loader
        self.use_session = use_session_dirs
        self.session_id = session_id or generate_session_id()

        self.temp_base = Path(temp_base)
        self.temp_base.mkdir(parents=True, exist_ok=True)
        self.faiss_base = Path(faiss_base)
        self.faiss_base.mkdir(parents=True, exist_ok=True)

        self.temp_dir = self._resolve_dir(self.temp_base)
        self.faiss_dir = self._resolve_dir(self.faiss_base)

    def _log_info(self, msg: str, **kwargs: Any) -> None:
        if self.log:
            self.log.info(msg, **kwargs)

    def _log_error(self, msg: str, **kwargs: Any) -> None:
        if self.log:
            self.log.error(msg, **kwargs)

    def _resolve_dir(self, base: Path) -> Path:
        if self.use_session:
            d = base / self.session_id
            d.mkdir(parents=True, exist_ok=True)
            return d
        return base

    def _split(
        self, docs: List[Document], chunk_size: int = 1000, chunk_overlap: int = 200
    ) -> List[Document]:
        """Split documents into chunks for indexing.

        Args:
            docs: Documents to split.
            chunk_size: Maximum chunk size in characters.
            chunk_overlap: Overlap between chunks.

        Returns:
            List of chunked Document objects.
        """
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        chunks = splitter.split_documents(docs)
        self._log_info("Documents split", chunks=len(chunks))
        return chunks

    def build_retriever(
        self,
        uploaded_files: Iterable,
        *,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        k: int = 5,
    ) -> Any:
        """Build a FAISS retriever from uploaded files.

        Args:
            uploaded_files: Iterable of file-like objects to ingest.
            chunk_size: Chunk size for text splitting.
            chunk_overlap: Overlap between chunks.
            k: Number of documents to retrieve.

        Returns:
            A LangChain retriever instance.

        Raises:
            DocumentPortalException: If retriever building fails.
        """
        try:
            paths = save_uploaded_files(uploaded_files, self.temp_dir)
            docs = load_documents(paths)
            if not docs:
                raise ValueError("No valid documents loaded")

            chunks = self._split(docs, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
            fm = FAISSManager(self.faiss_dir, self.model_loader)

            texts = [c.page_content for c in chunks]
            metas = [c.metadata for c in chunks]

            vs = fm.load_or_create(texts=texts, metadatas=metas)
            added = fm.add_documents(chunks)
            self._log_info("FAISS index updated", added=added, index=str(self.faiss_dir))

            return vs.as_retriever(search_type="similarity", search_kwargs={"k": k})

        except Exception as e:
            self._log_error("Failed to build retriever", error=str(e))
            raise DocumentPortalException("Failed to build retriever", cause=e) from e
