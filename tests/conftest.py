import os
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Force SQLite for tests before any app imports
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["JWT_ACCESS_SECRET"] = "test-secret-that-is-long-enough-for-hs256"
os.environ["JWT_ISSUER"] = "Dartoo"

from app.database import Base
from app.models import Conversation  # noqa: F401 – ensure model registered
from app.services.aegra_client import AegraClient


@pytest.fixture()
def db_engine():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def db_session(db_engine):
    Session = sessionmaker(bind=db_engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture()
def mock_aegra_client():
    client = AegraClient()
    client.create_thread = AsyncMock(return_value="thread-123")
    client.get_thread_state = AsyncMock(return_value={"values": {"messages": []}})
    client.run_message = AsyncMock(
        return_value={"messages": [{"type": "ai", "content": "hi"}]}
    )
    return client
