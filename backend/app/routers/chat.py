"""POST /api/chat — Server-Sent Events streaming assistant with RAG, tools and guardrails."""
import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from google.genai import types
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..ai import guardrails, rag, tools
from ..ai.client import get_client
from ..config import settings
from ..db import get_session
from ..models import ChatMessage, ChatSession
from ..schemas import ChatRequest

router = APIRouter(prefix="/api")
HISTORY_LIMIT = 10  # keep prompts (and tokens) small
MAX_TOOL_ROUNDS = 4

SAFETY = [
    types.SafetySetting(category=c, threshold="BLOCK_MEDIUM_AND_ABOVE")
    for c in ("HARM_CATEGORY_HARASSMENT", "HARM_CATEGORY_HATE_SPEECH",
              "HARM_CATEGORY_SEXUALLY_EXPLICIT", "HARM_CATEGORY_DANGEROUS_CONTENT")
]


def sse(payload: dict) -> str:
    return f"data: {json.dumps(payload)}\n\n"


async def _save(s: AsyncSession, sid: int, role: str, content: str) -> None:
    s.add(ChatMessage(session_id=sid, role=role, content=guardrails.scrub_pii(content)))
    await s.commit()


async def _history(s: AsyncSession, sid: int) -> list[types.Content]:
    rows = (await s.execute(
        select(ChatMessage).where(ChatMessage.session_id == sid).order_by(ChatMessage.id.desc()).limit(HISTORY_LIMIT)
    )).scalars().all()
    return [types.Content(role="user" if m.role == "user" else "model", parts=[types.Part(text=m.content)])
            for m in reversed(rows)]


async def _stream(req: ChatRequest, s: AsyncSession):
    if req.session_id and (sess := await s.get(ChatSession, req.session_id)):
        pass
    else:
        sess = ChatSession(patient_id=req.patient_id)
        s.add(sess)
        await s.commit()
        await s.refresh(sess)
    sid = sess.id
    pid = sess.patient_id  # trust the stored session, not the model

    contents = await _history(s, sid)
    await _save(s, sid, "user", req.message)

    if guardrails.is_emergency(req.message):  # never wait on the model for emergencies
        yield sse({"type": "emergency"})
        yield sse({"type": "text", "text": guardrails.EMERGENCY_NOTICE})
        await _save(s, sid, "assistant", guardrails.EMERGENCY_NOTICE)
        yield sse({"type": "done", "session_id": sid})
        return

    sources: list[str] = []
    ctx = ""
    try:
        chunks = await rag.search(s, req.message, k=3)
        sources = sorted({c.source for c in chunks})
        ctx = "\n\n".join(f"[{c.source}]\n{c.content}" for c in chunks)
    except Exception:  # RAG is best-effort (empty index / embedding quota)
        await s.rollback()
    user_text = f"Clinic context:\n{ctx or '(none)'}\n\nPatient message: {req.message}"
    contents.append(types.Content(role="user", parts=[types.Part(text=user_text)]))

    config = types.GenerateContentConfig(
        system_instruction=guardrails.SYSTEM_PROMPT, tools=[tools.DECLARATIONS], safety_settings=SAFETY,
        temperature=0.3, max_output_tokens=800,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )
    client, answer = get_client(), ""
    try:
        for _ in range(MAX_TOOL_ROUNDS):
            calls: list[types.Part] = []
            stream = await client.aio.models.generate_content_stream(
                model=settings.gemini_model, contents=contents, config=config)
            async for chunk in stream:
                for part in (chunk.candidates[0].content.parts or []) if chunk.candidates and chunk.candidates[0].content else []:
                    if part.function_call:
                        calls.append(part)
                    elif part.text:
                        answer += part.text
                        yield sse({"type": "text", "text": part.text})
            if not calls:
                break
            contents.append(types.Content(role="model", parts=calls))
            results = []
            for p in calls:
                fc = p.function_call
                yield sse({"type": "tool", "name": fc.name})
                out = await tools.dispatch(s, pid, fc.name, dict(fc.args or {}))
                results.append(types.Part.from_function_response(name=fc.name, response=out))
            contents.append(types.Content(role="user", parts=results))
    except Exception as e:  # surface a friendly error over the stream
        msg = f"Sorry, the assistant is unavailable right now ({type(e).__name__})."
        yield sse({"type": "error", "text": msg})
        return
    if sources:
        yield sse({"type": "sources", "sources": sources})
    await _save(s, sid, "assistant", answer)
    yield sse({"type": "done", "session_id": sid})


@router.post("/chat")
async def chat(req: ChatRequest, s: AsyncSession = Depends(get_session)):
    return StreamingResponse(_stream(req, s), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
