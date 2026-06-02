import pytest
from pydantic import ValidationError

from app.schemas import ConversationCreate, ConversationSummary


class TestConversationCreateDisclosureId:
    def test_no_disclosure_id(self):
        req = ConversationCreate()
        assert req.disclosure_id is None

    def test_valid_disclosure_id(self):
        req = ConversationCreate(disclosure_id="20250925800487")
        assert req.disclosure_id == "20250925800487"

    @pytest.mark.parametrize(
        "bad_id",
        [
            "123",           # too short
            "123456789012345",  # too long
            "abcdefghij1234",  # non-digit
            "2025092580048x",  # trailing letter
            "",              # empty string
        ],
    )
    def test_invalid_disclosure_id(self, bad_id):
        with pytest.raises(ValidationError):
            ConversationCreate(disclosure_id=bad_id)

    def test_title_and_disclosure_id_together(self):
        req = ConversationCreate(title="My Chat", disclosure_id="20250925800487")
        assert req.title == "My Chat"
        assert req.disclosure_id == "20250925800487"


class TestConversationSummaryDisclosureId:
    def test_summary_includes_disclosure_id_none(self):
        s = ConversationSummary(
            id="abc",
            title="test",
            disclosure_id=None,
            created_at="2026-01-01T00:00:00",
            updated_at="2026-01-01T00:00:00",
        )
        assert s.disclosure_id is None

    def test_summary_includes_disclosure_id_set(self):
        s = ConversationSummary(
            id="abc",
            title="test",
            disclosure_id="20250925800487",
            created_at="2026-01-01T00:00:00",
            updated_at="2026-01-01T00:00:00",
        )
        assert s.disclosure_id == "20250925800487"
