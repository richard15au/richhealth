"""Reusable AI client: Gemini (AI Studio / Vertex AI) or external OpenAI-compatible API."""
import json
from collections.abc import AsyncIterator
from functools import lru_cache

import httpx
from google import genai

from ..config import settings


def use_openai_compat() -> bool:
    if settings.ai_provider.lower() == "openai_compat":
        return True
    return bool(
        settings.openai_base_url
        and settings.openai_api_key
        and not settings.gemini_api_key
        and not settings.use_vertex_ai
    )


def _openai_headers() -> tuple[str, dict[str, str]]:
    if not settings.openai_base_url or not settings.openai_api_key:
        raise RuntimeError("OPENAI_BASE_URL and OPENAI_API_KEY must be set for openai_compat mode")
    if not settings.openai_model:
        raise RuntimeError("OPENAI_MODEL must be set for openai_compat mode")
    return settings.openai_base_url.rstrip("/"), {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }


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


async def openai_chat_stream(
    messages: list[dict], tools: list[dict] | None = None, max_tokens: int = 800
) -> AsyncIterator[tuple[str, object]]:
    """Stream text deltas and accumulated tool calls from an OpenAI-compatible /chat/completions API."""
    base, headers = _openai_headers()
    payload: dict = {
        "model": settings.openai_model,
        "messages": messages,
        "temperature": 0.3,
        "max_tokens": max_tokens,
        "stream": True,
    }
    if tools:
        payload["tools"] = tools

    pending: dict[int, dict] = {}
    async with httpx.AsyncClient(timeout=60) as http:
        async with http.stream("POST", f"{base}/chat/completions", headers=headers, json=payload) as res:
            if res.status_code >= 400:
                body = (await res.aread()).decode(errors="replace")[:300]
                raise RuntimeError(f"External AI HTTP {res.status_code}: {body}")
            async for line in res.aiter_lines():
                if not line.startswith("data: "):
                    continue
                raw = line[6:].strip()
                if not raw or raw == "[DONE]":
                    break
                data = json.loads(raw)
                choice = (data.get("choices") or [{}])[0]
                delta = choice.get("delta") or {}
                if delta.get("content"):
                    yield ("text", delta["content"])
                for tc in delta.get("tool_calls") or []:
                    idx = tc.get("index", 0)
                    slot = pending.setdefault(
                        idx, {"id": tc.get("id") or f"call_{idx}", "type": "function", "function": {"name": "", "arguments": ""}}
                    )
                    if tc.get("id"):
                        slot["id"] = tc["id"]
                    fn = tc.get("function") or {}
                    if fn.get("name"):
                        slot["function"]["name"] += fn["name"]
                    if fn.get("arguments"):
                        slot["function"]["arguments"] += fn["arguments"]

    if pending:
        yield ("tool_calls", [pending[i] for i in sorted(pending)])


async def openai_chat_once(messages: list[dict], max_tokens: int = 1200) -> str:
    """Single non-streaming completion for structured extraction."""
    base, headers = _openai_headers()
    payload = {
        "model": settings.openai_model,
        "messages": messages,
        "temperature": 0.1,
        "max_tokens": max_tokens,
    }
    async with httpx.AsyncClient(timeout=60) as http:
        res = await http.post(f"{base}/chat/completions", headers=headers, json=payload)
        res.raise_for_status()
        return res.json()["choices"][0]["message"]["content"]


async def embed(texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list[list[float]]:
    if use_openai_compat():
        if not settings.openai_embedding_model:
            raise RuntimeError("OPENAI_EMBEDDING_MODEL is not set")
        base, headers = _openai_headers()
        async with httpx.AsyncClient(timeout=30) as http:
            res = await http.post(
                f"{base}/embeddings",
                headers=headers,
                json={"model": settings.openai_embedding_model, "input": texts},
            )
            res.raise_for_status()
            return [row["embedding"] for row in res.json()["data"]]

    from google.genai import types

    res = await get_client().aio.models.embed_content(
        model=settings.gemini_embedding_model,
        contents=texts,
        config=types.EmbedContentConfig(
            task_type=task_type, output_dimensionality=settings.embedding_dim
        ),
    )
    return [e.values for e in res.embeddings]
