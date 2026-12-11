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


async def search(session: AsyncSession, query: str, k: int = 4) -> list[ClinicChunk]:
    [vec] = await embed([query], task_type="RETRIEVAL_QUERY")
    stmt = select(ClinicChunk).order_by(ClinicChunk.embedding.cosine_distance(vec)).limit(k)
    return list((await session.execute(stmt)).scalars())
