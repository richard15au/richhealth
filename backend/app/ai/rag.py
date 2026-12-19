"""$0 RAG: chunk clinic markdown, embed with Gemini, store/search in pgvector."""
import re
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import ClinicChunk
from .client import embed

DOCS_DIR = Path(__file__).resolve().parents[2] / "clinic_docs"


def chunk_markdown(text: str, max_chars: int = 900) -> list[str]:
    """Split on headings, then pack paragraphs up to max_chars."""
    sections = re.split(r"\n(?=#{1,3} )", text.strip())
    chunks: list[str] = []
    for sec in sections:
        buf = ""
        for para in re.split(r"\n\s*\n", sec):
            if buf and len(buf) + len(para) > max_chars:
                chunks.append(buf.strip())
                buf = ""
            buf += para + "\n\n"
        if buf.strip():
            chunks.append(buf.strip())
    return chunks


async def ingest(session: AsyncSession, docs_dir: Path = DOCS_DIR) -> int:
    await session.execute(delete(ClinicChunk))
    total = 0
    for path in sorted(docs_dir.glob("*.md")):
        chunks = chunk_markdown(path.read_text())
        vectors = await embed(chunks)
        for i, (c, v) in enumerate(zip(chunks, vectors, strict=True)):
            session.add(ClinicChunk(source=path.name, chunk_index=i, content=c, embedding=v))
        total += len(chunks)
    await session.commit()
    return total


def keyword_search(query: str, k: int = 3, docs_dir: Path = DOCS_DIR) -> list[ClinicChunk]:
    """Zero-cost fallback when pgvector embeddings aren't configured or indexed."""
    terms = {w for w in re.findall(r"[a-z0-9]{3,}", query.lower())}
    if not terms:
        return []
    scored: list[tuple[int, str, int, str]] = []
    for path in sorted(docs_dir.glob("*.md")):
        for i, chunk in enumerate(chunk_markdown(path.read_text())):
            low = chunk.lower()
            score = sum(1 for t in terms if t in low)
            if score:
                scored.append((score, path.name, i, chunk))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [ClinicChunk(source=src, chunk_index=i, content=c) for _, src, i, c in scored[:k]]


async def search(session: AsyncSession, query: str, k: int = 4) -> list[ClinicChunk]:
    try:
        [vec] = await embed([query], task_type="RETRIEVAL_QUERY")
        stmt = select(ClinicChunk).order_by(ClinicChunk.embedding.cosine_distance(vec)).limit(k)
        rows = list((await session.execute(stmt)).scalars())
        if rows:
            return rows
    except Exception:
        await session.rollback()
    return keyword_search(query, k=k)
