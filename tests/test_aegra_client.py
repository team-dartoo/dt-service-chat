"""Tests for AegraClient.run_message payload shape."""

import json
from unittest.mock import MagicMock, patch

import pytest

from app.services.aegra_client import AegraClient


class _StreamResponse:
    """Mock httpx streaming response that yields SSE lines."""

    def __init__(self, lines: list[str]):
        self._lines = lines

    def raise_for_status(self):
        pass

    async def aiter_lines(self):
        for line in self._lines:
            yield line


class _StreamCM:
    """Async context manager returned by client.stream()."""

    def __init__(self, response):
        self._response = response

    async def __aenter__(self):
        return self._response

    async def __aexit__(self, *args):
        return False


class _FakeAsyncClient:
    """Drop-in replacement for httpx.AsyncClient that captures payloads."""

    def __init__(self, captured: dict, lines: list[str], **kwargs):
        self._captured = captured
        self._lines = lines

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def stream(self, method, url, *, json, headers):
        self._captured.update(json)
        response = _StreamResponse(self._lines)
        return _StreamCM(response)


def _sse_values_lines():
    """SSE lines for a successful values event with one AI message."""
    data = json.dumps({"messages": [{"type": "ai", "content": "ok"}]})
    return ["event: values", f"data: {data}", ""]


@pytest.fixture()
def aegra_client():
    return AegraClient()


@pytest.mark.asyncio
async def test_run_message_payload_with_disclosure_id(aegra_client):
    """Payload includes input.disclosure_id when disclosure_id is provided."""
    captured: dict = {}
    lines = _sse_values_lines()

    with patch(
        "app.services.aegra_client.httpx.AsyncClient",
        lambda **kw: _FakeAsyncClient(captured, lines, **kw),
    ):
        result = await aegra_client.run_message(
            "thread-1", "Hello?", "req-1", disclosure_id="20250925800487"
        )

    assert captured["input"]["disclosure_id"] == "20250925800487"
    assert captured["input"]["messages"] == [{"type": "human", "content": "Hello?"}]
    assert result["messages"][-1]["content"] == "ok"


@pytest.mark.asyncio
async def test_run_message_payload_without_disclosure_id(aegra_client):
    """Payload omits input.disclosure_id entirely when not provided."""
    captured: dict = {}
    lines = _sse_values_lines()

    with patch(
        "app.services.aegra_client.httpx.AsyncClient",
        lambda **kw: _FakeAsyncClient(captured, lines, **kw),
    ):
        await aegra_client.run_message("thread-1", "Hello?", "req-2")

    assert "disclosure_id" not in captured["input"]
    assert captured["input"]["messages"] == [{"type": "human", "content": "Hello?"}]


@pytest.mark.asyncio
async def test_run_message_disclosure_id_not_in_message_content(aegra_client):
    """disclosure_id must NOT appear inside any message content string."""
    captured: dict = {}
    lines = _sse_values_lines()

    with patch(
        "app.services.aegra_client.httpx.AsyncClient",
        lambda **kw: _FakeAsyncClient(captured, lines, **kw),
    ):
        await aegra_client.run_message(
            "thread-1", "What is the revenue?", "req-3",
            disclosure_id="20250925800487",
        )

    for msg in captured["input"]["messages"]:
        assert "20250925800487" not in msg.get("content", "")
