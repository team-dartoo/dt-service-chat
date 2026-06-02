import re
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


class ChatMessage(BaseModel):
    id: Optional[str] = None
    type: str
    content: Any
    tool_calls: Optional[list[dict[str, Any]]] = None


class ConversationCreate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=255)
    disclosure_id: Optional[str] = Field(default=None, max_length=14)

    @field_validator("disclosure_id")
    @classmethod
    def validate_disclosure_id(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not re.fullmatch(r"\d{14}", v):
            raise ValueError("disclosure_id must be exactly 14 digits")
        return v


class ConversationSummary(BaseModel):
    id: str
    title: str
    disclosure_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ConversationDetail(ConversationSummary):
    messages: list[ChatMessage]


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


class MessageResponse(BaseModel):
    conversation: ConversationSummary
    messages: list[ChatMessage]


class ConversationListResponse(BaseModel):
    conversations: list[ConversationSummary]
