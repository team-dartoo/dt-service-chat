"""API-level tests using FastAPI TestClient with SQLite."""

import os
import time
from unittest.mock import AsyncMock, patch

import jwt
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Conversation  # noqa: F401

JWT_SECRET = "test-secret-that-is-long-enough-for-hs256"
JWT_ISSUER = "Dartoo"


def _make_token(user_id="user@test.com", nickname="Tester"):
    return jwt.encode(
        {
            "sub": user_id,
            "nickname": nickname,
            "iss": JWT_ISSUER,
            "exp": int(time.time()) + 3600,
        },
        JWT_SECRET,
        algorithm="HS256",
    )


@pytest.fixture()
def _db_engine():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def client(_db_engine):
    Session = sessionmaker(bind=_db_engine)

    def _get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db

    mock_client = AsyncMock()
    mock_client.create_thread = AsyncMock(return_value="thread-xyz")

    with patch("app.routers.chat.AegraClient", return_value=mock_client):
        from fastapi.testclient import TestClient

        with TestClient(app) as c:
            yield c

    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers():
    token = _make_token()
    return {"Authorization": f"Bearer {token}"}


class TestCreateConversationAPI:
    def test_generic_create_empty_body(self, client, auth_headers):
        resp = client.post(
            "/api/chat/conversations", json={}, headers=auth_headers
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "id" in data
        assert data["disclosure_id"] is None

    def test_generic_create_no_disclosure_id(self, client, auth_headers):
        resp = client.post(
            "/api/chat/conversations",
            json={"title": "Hello"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "Hello"
        assert data["disclosure_id"] is None

    def test_disclosure_linked_create(self, client, auth_headers):
        resp = client.post(
            "/api/chat/conversations",
            json={"disclosure_id": "20250925800487"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["disclosure_id"] == "20250925800487"
        assert data["title"] == "공시 Q&A 20250925800487"

    def test_disclosure_linked_with_title(self, client, auth_headers):
        resp = client.post(
            "/api/chat/conversations",
            json={"title": "Disclosure Chat", "disclosure_id": "12345678901234"},
            headers=auth_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "Disclosure Chat"
        assert data["disclosure_id"] == "12345678901234"

    def test_invalid_disclosure_id_rejected(self, client, auth_headers):
        resp = client.post(
            "/api/chat/conversations",
            json={"disclosure_id": "abc"},
            headers=auth_headers,
        )
        assert resp.status_code == 422

    def test_unauthenticated_create(self, client):
        resp = client.post("/api/chat/conversations", json={})
        assert resp.status_code == 401


class TestStartupPatch:
    """Verify the idempotent startup column-patch logic."""

    def test_patch_adds_disclosure_id_to_existing_table(self):
        engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        # Simulate an existing table without disclosure_id
        with engine.begin() as conn:
            conn.execute(
                __import__("sqlalchemy").text(
                    "CREATE TABLE conversations ("
                    "id VARCHAR(36) PRIMARY KEY, "
                    "user_id VARCHAR(255) NOT NULL, "
                    "username VARCHAR(255) NOT NULL, "
                    "title VARCHAR(255) NOT NULL DEFAULT 'x', "
                    "aegra_thread_id VARCHAR(128) NOT NULL UNIQUE, "
                    "created_at DATETIME, "
                    "updated_at DATETIME)"
                )
            )

        from app.main import _patch_existing_db
        import app.main as main_mod

        original_engine = main_mod.engine
        main_mod.engine = engine
        try:
            _patch_existing_db()

            insp = __import__("sqlalchemy").inspect(engine)
            cols = {c["name"] for c in insp.get_columns("conversations")}
            assert "disclosure_id" in cols

            # Idempotent: second call must not fail when column already exists
            _patch_existing_db()
        finally:
            main_mod.engine = original_engine

        engine.dispose()
