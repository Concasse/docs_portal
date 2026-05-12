"""Compare router — document comparison endpoints."""

import os
import shutil
from pathlib import Path

import fitz
from fastapi import APIRouter, Depends, File, UploadFile

from api.dependencies import get_model_loader
from api.models.responses import CompareResponse, ErrorResponse
from exception.custom_exception import DocumentPortalException
from src.document_compare.document_comparator import DocumentComparatorLLM
from utils.document_ops import FastAPIFileAdapter
from utils.file_io import generate_session_id
from utils.model_loader import ModelLoader

router = APIRouter()

COMPARE_BASE = os.getenv("COMPARE_BASE", "data/document_compare")


def _save_and_combine(ref_adapter: FastAPIFileAdapter, act_adapter: FastAPIFileAdapter) -> tuple[str, str]:
    """Save two PDFs and combine their text for comparison.

    Returns:
        Tuple of (combined_text, session_id).
    """
    session_id = generate_session_id()
    session_path = Path(COMPARE_BASE) / session_id
    session_path.mkdir(parents=True, exist_ok=True)

    parts = []
    for adapter, label in [(ref_adapter, "reference"), (act_adapter, "actual")]:
        file_path = session_path / (adapter.name or f"{label}.pdf")
        data = adapter.getbuffer()
        file_path.write_bytes(data)

        text_chunks = []
        with fitz.open(stream=data, filetype="pdf") as doc:
            for page_num in range(doc.page_count):
                page = doc.load_page(page_num)
                text = page.get_text()
                if text.strip():
                    text_chunks.append(f"\n --- Page {page_num + 1} --- \n{text}")
        parts.append(f"Document: {adapter.name}\n" + "\n".join(text_chunks))

    combined_text = "\n\n".join(parts)
    return combined_text, session_id


@router.post(
    "/",
    response_model=CompareResponse,
    summary="Compare two documents",
    description="Upload a reference and actual PDF document to identify page-level differences using LLM analysis.",
    responses={
        400: {"model": ErrorResponse, "description": "Missing files or invalid format"},
        500: {"model": ErrorResponse, "description": "Comparison processing error"},
    },
)
async def compare_documents(
    reference: UploadFile = File(...),
    actual: UploadFile = File(...),
    model_loader: ModelLoader = Depends(get_model_loader),
) -> CompareResponse:
    ref_adapter = FastAPIFileAdapter(reference)
    act_adapter = FastAPIFileAdapter(actual)
    combined_text, session_id = _save_and_combine(ref_adapter, act_adapter)
    comp = DocumentComparatorLLM(model_loader=model_loader)
    df = comp.compare_documents(combined_text)
    return CompareResponse(
        rows=df.to_dict(orient="records"),
        session_id=session_id,
    )
