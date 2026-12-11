import pytest

from app.ai.guardrails import is_emergency, scrub_pii
from app.ai.rag import DOCS_DIR, chunk_markdown


@pytest.mark.parametrize("t", [
    "I have chest pain", "I'm having trouble breathing", "severe bleeding from my leg",
    "my dad might be having a stroke", "I can't breathe",
])
def test_emergency_detected(t):
    assert is_emergency(t)


@pytest.mark.parametrize("t", ["Do I need to fast for a blood test?", "Find a dermatologist this week"])
def test_not_emergency(t):
    assert not is_emergency(t)


def test_scrub_pii():
    out = scrub_pii("Email me at jo@example.com or call 0412 345 678. Medicare 2123 45670 1, SSN 123-45-6789")
    for leaked in ("jo@example.com", "0412 345 678", "2123 45670", "123-45-6789"):
        assert leaked not in out
    assert "[EMAIL]" in out and "[PHONE]" in out and "[SSN]" in out


def test_scrub_keeps_plain_text():
    assert scrub_pii("I need to fast for 8 hours") == "I need to fast for 8 hours"


def test_chunking_clinic_docs():
    for p in DOCS_DIR.glob("*.md"):
        chunks = chunk_markdown(p.read_text())
        assert chunks and all(len(c) < 1500 for c in chunks)
