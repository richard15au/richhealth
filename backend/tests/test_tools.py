import asyncio

from app.ai import tools
from app.main import app


def test_unauthenticated_tool_blocked():
    out = asyncio.run(tools.dispatch(None, None, "book_appointment", {}))
    assert "error" in out


def test_routes_registered():
    paths = set(app.openapi()["paths"])
    assert {"/api/chat", "/api/documents/analyze", "/api/appointments", "/api/doctors", "/health"} <= paths
