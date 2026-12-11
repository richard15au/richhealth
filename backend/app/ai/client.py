"""Reusable Gemini client: AI Studio (API key) or Vertex AI, chosen via env vars only."""
from functools import lru_cache

from google import genai

from ..config import settings


@lru_cache
def get_client() -> genai.Client:
    if settings.use_vertex_ai:
        if not settings.gcp_project_id:
            raise RuntimeError("USE_VERTEX_AI=true requires GCP_PROJECT_ID")
        return genai.Client(
            vertexai=True, project=settings.gcp_project_id, location=settings.gcp_location
        )
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is not set (get a free key at aistudio.google.com)")
    return genai.Client(api_key=settings.gemini_api_key)


async def embed(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
    from google.genai import types

    res = await get_client().aio.models.embed_content(
        model=settings.gemini_embedding_model,
        contents=texts,
        config=types.EmbedContentConfig(
            task_type=task_type, output_dimensionality=settings.embedding_dim
        ),
    )
    return [e.values for e in res.embeddings]
