"""Chat router — RAG chat index and query endpoints."""

import os
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from api.dependencies import get_model_loader
from api.models.responses import ChatIndexResponse, ChatQueryResponse, ErrorResponse
from src.document_chat.retrieval import ConversationalRAG
from src.document_ingestion.data_ingestion import ChatIngestor
from utils.document_ops import FastAPIFileAdapter
from utils.model_loader import ModelLoader

UPLOAD_BASE = os.getenv("UPLOAD_BASE", "data")
FAISS_BASE = os.getenv("FAISS_BASE", "faiss_index")
FAISS_INDEX_NAME = os.getenv("FAISS_INDEX_NAME", "index")

router = APIRouter()


@router.post(
    "/index",
    response_model=ChatIndexResponse,
    summary="Build chat index from documents",
    description="Upload one or more documents to build a FAISS vector index for RAG-based chat queries.",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid files or parameters"},
        500: {"model": ErrorResponse, "description": "Indexing processing error"},
    },
)
async def chat_build_index(
    files: List[UploadFile] = File(...),
    session_id: Optional[str] = Form(None),
    use_session_dirs: bool = Form(True),
    chunk_size: int = Form(1000),
    chunk_overlap: int = Form(200),
    k: int = Form(5),
    model_loader: ModelLoader = Depends(get_model_loader),
) -> ChatIndexResponse:
    wrapped = [FastAPIFileAdapter(f) for f in files]

    ci = ChatIngestor(
        model_loader=model_loader,
        temp_base=UPLOAD_BASE,
        faiss_base=FAISS_BASE,
        use_session_dirs=use_session_dirs,
        session_id=session_id or None,
    )

    ci.build_retriever(wrapped, chunk_size=chunk_size, chunk_overlap=chunk_overlap, k=k)

    return ChatIndexResponse(
        session_id=ci.session_id,
        k=k,
        use_session_dirs=use_session_dirs,
    )


@router.post(
    "/query",
    response_model=ChatQueryResponse,
    summary="Query the chat index",
    description="Ask a question against a previously built document index using RAG-based retrieval and LLM generation.",
    responses={
        400: {"model": ErrorResponse, "description": "Missing session ID or invalid query"},
        500: {"model": ErrorResponse, "description": "Query processing error"},
    },
)
async def chat_query(
    question: str = Form(...),
    session_id: Optional[str] = Form(None),
    use_session_dirs: bool = Form(True),
    k: int = Form(5),
    model_loader: ModelLoader = Depends(get_model_loader),
) -> ChatQueryResponse:
    if use_session_dirs and not session_id:
        raise HTTPException(
            status_code=400,
            detail="Session ID is required when use_session_dirs=True",
        )

    index_dir = os.path.join(FAISS_BASE, session_id) if use_session_dirs else FAISS_BASE

    if not os.path.isdir(index_dir):
        raise HTTPException(
            status_code=404, detail=f"FAISS index not found at: {index_dir}"
        )

    rag = ConversationalRAG(session_id=session_id, model_loader=model_loader)
    rag.load_retriever_from_faiss(index_dir, k=k, index_name=FAISS_INDEX_NAME)
    response = rag.invoke(question, chat_history=[])

    return ChatQueryResponse(
        answer=response,
        session_id=session_id,
        k=k,
        engine="LCEL-RAG",
    )
