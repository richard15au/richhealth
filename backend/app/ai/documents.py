"""Multimodal lab report / prescription analysis with Gemini structured output."""
from typing import Literal

from google.genai import types
from pydantic import BaseModel, Field

from ..config import settings
from .client import get_client


class LabMetric(BaseModel):
    name: str
    value: str
    unit: str = ""
    reference_range: str = ""
    flag: Literal["low", "normal", "high", "unknown"] = "unknown"


class Medication(BaseModel):
    name: str
    strength: str = ""
    dosage_schedule: str = Field("", description="e.g. 1 tablet twice daily with food")
    duration: str = ""


class DocumentAnalysis(BaseModel):
    document_type: Literal["lab_report", "prescription"]
    metrics: list[LabMetric] = []
    medications: list[Medication] = []
    questions_for_doctor: list[str] = []
    plain_summary: str = Field(description="Plain-English summary, no diagnosis")


PROMPT = (
    "You are helping a patient understand a document (synthetic sample data). Extract the structured "
    "fields faithfully from the file. For lab reports fill metrics with value vs reference range and "
    "flag. For prescriptions fill medications and dosage schedule. Suggest 3-5 questions to ask the doctor. "
    "Write a plain-English summary. Do NOT diagnose, prescribe, or change doses; say a doctor must interpret results."
)

ALLOWED = {"application/pdf", "image/png", "image/jpeg"}


async def analyze(data: bytes, mime_type: str) -> DocumentAnalysis:
    res = await get_client().aio.models.generate_content(
        model=settings.gemini_model,
        contents=[types.Part.from_bytes(data=data, mime_type=mime_type), PROMPT],
        config=types.GenerateContentConfig(
            response_mime_type="application/json", response_schema=DocumentAnalysis, temperature=0.1
        ),
    )
    if isinstance(res.parsed, DocumentAnalysis):
        return res.parsed
    return DocumentAnalysis.model_validate_json(res.text)
