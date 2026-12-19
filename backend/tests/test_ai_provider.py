from pathlib import Path

from app.ai import client, documents, rag, tools
from app.config import settings


def test_openai_tools_match_gemini_tools():
    gemini_names = {fd.name for fd in tools.DECLARATIONS.function_declarations}
    openai_names = {t["function"]["name"] for t in tools.OPENAI_TOOLS}
    assert openai_names == gemini_names == {
        "find_doctors",
        "get_my_appointments",
        "book_appointment",
        "cancel_appointment",
    }


def test_keyword_rag_fallback():
    hits = rag.keyword_search("Do I need to fast for a blood test?", k=3)
    assert hits
    assert any(h.source == "lab-prep-guidelines.md" for h in hits)


def test_provider_switch(monkeypatch):
    monkeypatch.setattr(settings, "ai_provider", "openai_compat")
    assert client.use_openai_compat() is True

    monkeypatch.setattr(settings, "ai_provider", "gemini")
    monkeypatch.setattr(settings, "gemini_api_key", "")
    monkeypatch.setattr(settings, "use_vertex_ai", False)
    monkeypatch.setattr(settings, "openai_base_url", "http://example.test/v1")
    monkeypatch.setattr(settings, "openai_api_key", "test-key")
    assert client.use_openai_compat() is True

    monkeypatch.setattr(settings, "gemini_api_key", "fake-gemini")
    assert client.use_openai_compat() is False


def test_pdf_text_and_json_fence_helpers():
    pdf = Path(__file__).resolve().parents[1] / "samples" / "sample-lab-report.pdf"
    extracted = documents._extract_pdf_text(pdf.read_bytes())
    assert "Hemoglobin" in extracted and "Fasting glucose" in extracted
    assert documents._strip_json_fences('```json\n{"a": 1}\n```') == '{"a": 1}'
