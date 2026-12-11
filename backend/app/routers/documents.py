from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from ..ai import documents as docs
from ..db import get_session
from ..models import DocType, UploadedDocument

router = APIRouter(prefix="/api/documents")
MAX_BYTES = 8 * 1024 * 1024


@router.post("/analyze", response_model=docs.DocumentAnalysis)
async def analyze(
    file: UploadFile = File(...),
    patient_id: int | None = Form(None),
    s: AsyncSession = Depends(get_session),
):
    mime = file.content_type or ""
    if mime not in docs.ALLOWED:
        raise HTTPException(415, "Upload a PDF, PNG or JPG (synthetic sample data only).")
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File too large (max 8 MB).")
    try:
        result = await docs.analyze(data, mime)
    except RuntimeError as e:
        raise HTTPException(503, str(e)) from e
    s.add(UploadedDocument(
        patient_id=patient_id, doc_type=DocType(result.document_type), filename=file.filename or "upload",
        extracted_json=result.model_dump(), plain_summary=result.plain_summary,
    ))
    await s.commit()
    return result
