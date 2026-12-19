"""Multimodal lab report / prescription analysis (Gemini or external OpenAI-compatible)."""
import base64
import json
import re
from typing import Literal

from google.genai import types
from pydantic import BaseModel, Field

from ..config import settings
from .client import get_client, openai_chat_once, use_openai_compat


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


def _extract_pdf_text(data: bytes) -> str:
    """Lightweight extraction of text literals from simple uncompressed PDFs."""
    text = data.decode("latin-1", errors="ignore")
    parts = re.findall(r"\(([^()]{2,})\)\s*Tj", text)
    return "\n".join(parts) if parts else text[:4000]


def _strip_json_fences(raw: str) -> str:
    s = raw.strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s, flags=re.I)
    return s.strip()


async def analyze(data: bytes, mime_type: str) -> DocumentAnalysis:
    if use_openai_compat():
        schema_hint = json.dumps(DocumentAnalysis.model_json_schema())
        instruction = f"{PROMPT}\n\nReturn ONLY valid JSON matching this schema:\n{schema_hint}"
        if mime_type.startswith("image/"):
            b64 = base64.b64encode(data).decode()
            user_content: object = [
                {"type": "text", "text": instruction},
                {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}},
            ]
        else:
            extracted = _extract_pdf_text(data)
            user_content = f"{instruction}\n\nDocument text:\n{extracted}"
        raw = await openai_chat_once([{"role": "user", "content": user_content}])
        return DocumentAnalysis.model_validate_json(_strip_json_fences(raw))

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
