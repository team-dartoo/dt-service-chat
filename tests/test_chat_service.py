import pytest
from unittest.mock import AsyncMock

from app.models import Conversation
from app.services.chat_service import ChatService


@pytest.fixture()
def chat_service(mock_aegra_client):
    return ChatService(mock_aegra_client)


@pytest.mark.asyncio
async def test_create_generic_conversation(db_session, chat_service):
    conv = await chat_service.create_conversation(
        db_session, "user1", "Alice", None, "req-1"
    )
    assert conv.id
    assert conv.user_id == "user1"
    assert conv.disclosure_id is None
    assert conv.aegra_thread_id == "thread-123"


@pytest.mark.asyncio
async def test_create_disclosure_linked_conversation(db_session, chat_service):
    conv = await chat_service.create_conversation(
        db_session,
        "user1",
        "Alice",
        None,
        "req-2",
        disclosure_id="20250925800487",
    )
    assert conv.disclosure_id == "20250925800487"
    assert conv.title == "공시 Q&A 20250925800487"

    # Verify persisted
    fetched = db_session.query(Conversation).filter_by(id=conv.id).first()
    assert fetched is not None
    assert fetched.disclosure_id == "20250925800487"
    assert fetched.title == "공시 Q&A 20250925800487"


@pytest.mark.asyncio
async def test_create_conversation_with_title_and_disclosure_id(
    db_session, chat_service
):
    conv = await chat_service.create_conversation(
        db_session,
        "user1",
        "Alice",
        "Custom Title",
        "req-3",
        disclosure_id="12345678901234",
    )
    assert conv.title == "Custom Title"
    assert conv.disclosure_id == "12345678901234"


@pytest.mark.asyncio
async def test_create_conversation_default_title_when_none(db_session, chat_service):
    conv = await chat_service.create_conversation(
        db_session, "user1", "Alice", None, "req-4"
    )
    # Default title follows "[yy/mm/dd] HH:MM" pattern
    import re
    assert re.fullmatch(r"\[\d{2}/\d{2}/\d{2}\] \d{2}:\d{2}", conv.title)


@pytest.mark.asyncio
async def test_disclosure_linked_default_title(db_session, chat_service):
    """Disclosure-linked conversation without explicit title gets disclosure-aware title."""
    conv = await chat_service.create_conversation(
        db_session,
        "user1",
        "Alice",
        None,
        "req-5",
        disclosure_id="20250925800487",
    )
    assert conv.title == "공시 Q&A 20250925800487"


@pytest.mark.asyncio
async def test_disclosure_linked_explicit_title_overrides_default(db_session, chat_service):
    """Explicit title takes precedence over disclosure-aware default."""
    conv = await chat_service.create_conversation(
        db_session,
        "user1",
        "Alice",
        "My Custom Title",
        "req-6",
        disclosure_id="20250925800487",
    )
    assert conv.title == "My Custom Title"


@pytest.mark.asyncio
async def test_send_message_propagates_disclosure_id(db_session, chat_service):
    """send_message passes conversation.disclosure_id to aegra_client.run_message."""
    conv = await chat_service.create_conversation(
        db_session,
        "user1",
        "Alice",
        None,
        "req-7",
        disclosure_id="20250925800487",
    )
    chat_service.aegra_client.run_message = AsyncMock(
        return_value={"messages": [{"type": "ai", "content": "answer"}]}
    )
    await chat_service.send_message(
        db_session, conv.id, "user1", "Hello?", "req-8"
    )
    chat_service.aegra_client.run_message.assert_awaited_once_with(
        "thread-123", "Hello?", "req-8", disclosure_id="20250925800487"
    )


@pytest.mark.asyncio
async def test_send_message_generic_omits_disclosure_id(db_session, chat_service):
    """send_message passes disclosure_id=None for generic conversations."""
    conv = await chat_service.create_conversation(
        db_session,
        "user1",
        "Alice",
        None,
        "req-9",
    )
    chat_service.aegra_client.run_message = AsyncMock(
        return_value={"messages": [{"type": "ai", "content": "answer"}]}
    )
    await chat_service.send_message(
        db_session, conv.id, "user1", "Hi", "req-10"
    )
    chat_service.aegra_client.run_message.assert_awaited_once_with(
        "thread-123", "Hi", "req-10", disclosure_id=None
    )
