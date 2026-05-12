"""Analyze router — document analysis endpoints."""

from fastapi import APIRouter, Depends, File, UploadFile

from api.dependencies import get_model_loader
from api.models.responses import AnalyzeResponse, ErrorResponse
from src.document_analyzer.data_analysis import DocumentAnalyzer
from utils.document_ops import FastAPIFileAdapter, read_pdf_via_handler
from utils.model_loader import ModelLoader

router = APIRouter()


@router.post(
    "/",
    response_model=AnalyzeResponse,
    summary="Analyze a document",
    description="Upload a PDF document and receive structured metadata including title, author, summary, and sentiment analysis.",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid file format or empty upload"},
        500: {"model": ErrorResponse, "description": "Analysis processing error"},
    },
)
async def analyze_document(
    file: UploadFile = File(...),
    model_loader: ModelLoader = Depends(get_model_loader),
) -> AnalyzeResponse:
    adapter = FastAPIFileAdapter(file)
    text = read_pdf_via_handler(adapter)
    analyzer = DocumentAnalyzer(model_loader=model_loader)
    result = analyzer.analyze_document(text)
    return AnalyzeResponse(**result)
