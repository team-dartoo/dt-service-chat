# Chat Service API

## Overview

`dt-service-chat` is the browser-facing chat service.

- Base URL: `http://localhost:9805`
- API prefix: `/api/chat`
- Auth: Bearer access token from `dt-service-user`
- Token validation: offline JWT verification using `JWT_ACCESS_SECRET`
- Current scope: general Q&A chat backed by `dt-service-aegra`

This service stores conversation metadata in PostgreSQL and relays actual chat execution to Aegra.

---

## Authentication

All chat endpoints require:

```http
Authorization: Bearer <access-token>
```

### Token requirements

- algorithm: `HS256`
- issuer: `Dartoo`
- required claims:
  - `sub`
  - `exp`
  - `iss`

### User identity mapping

- `sub` claim is treated as the chat owner id
- current implementation uses **email string** as `user_id`
- `nickname` claim is used as `username`
- if `nickname` is missing, `sub(email)` is used as fallback username

### Auth error responses

| Status | Detail |
|---|---|
| `401` | `Missing bearer token` |
| `401` | `Token expired` |
| `401` | `Invalid access token` |
| `401` | `Missing subject in token` |
| `500` | `JWT_ACCESS_SECRET is not configured` |

---

## CORS

Browser access is currently allowed from:

- `http://localhost:3000`
- `http://127.0.0.1:3000`

Credentials are allowed.

---

## Health / Root

### `GET /health`

Response:

```json
{
  "status": "healthy"
}
```

### `GET /`

Response:

```json
{
  "service": "chat-service",
  "version": "1.0.0"
}
```

---

## Data Model Summary

### ConversationSummary

```json
{
  "id": "string",
  "title": "string",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### ChatMessage

```json
{
  "id": "string | null",
  "type": "human | ai",
  "content": "string | object",
  "tool_calls": []
}
```

### MessageResponse

```json
{
  "conversation": {
    "id": "string",
    "title": "string",
    "created_at": "datetime",
    "updated_at": "datetime"
  },
  "messages": []
}
```

---

## Endpoints

### 1. List conversations

`GET /api/chat/conversations`

Returns the authenticated user's conversations ordered by `updated_at desc`.

#### Response

```json
{
  "conversations": [
    {
      "id": "3d68fa5b-c41b-4432-986b-02b09acf1df3",
      "title": "[26/04/10] 18:37",
      "created_at": "2026-04-10T09:37:57.789513",
      "updated_at": "2026-04-10T09:37:57.789514"
    }
  ]
}
```

---

### 2. Create conversation

`POST /api/chat/conversations`

Creates a new conversation and an Aegra thread.

#### Request body

```json
{
  "title": "optional string"
}
```

`title` is optional.

#### Default title behavior

If `title` is omitted, the service generates a KST-based title:

```text
[YY/MM/DD] HH:MM
```

Example:

```text
[26/04/10] 18:37
```

#### Response

```json
{
  "id": "3d68fa5b-c41b-4432-986b-02b09acf1df3",
  "title": "[26/04/10] 18:37",
  "created_at": "2026-04-10T09:37:57.789513",
  "updated_at": "2026-04-10T09:37:57.789514"
}
```

---

### 3. Get conversation detail

`GET /api/chat/conversations/{conversation_id}`

Returns conversation metadata and normalized messages.

#### Response

```json
{
  "id": "3d68fa5b-c41b-4432-986b-02b09acf1df3",
  "title": "최종 재검증",
  "created_at": "2026-04-10T09:37:57.789513",
  "updated_at": "2026-04-10T09:40:10.129003",
  "messages": [
    {
      "id": "...",
      "type": "human",
      "content": "안녕하세요"
    },
    {
      "id": "...",
      "type": "ai",
      "content": "안녕하세요. 무엇을 도와드릴까요?"
    }
  ]
}
```

#### Errors

| Status | Detail |
|---|---|
| `404` | `Conversation not found` |
| `502` | upstream Aegra error |

---

### 4. Send message

`POST /api/chat/conversations/{conversation_id}/messages`

Sends a user message to Aegra and returns the updated message list.

#### Request body

```json
{
  "content": "안녕하세요. 자기소개 해주세요."
}
```

#### Validation

- `content` min length: `1`
- `content` max length: `4000`

#### Response

```json
{
  "conversation": {
    "id": "3d68fa5b-c41b-4432-986b-02b09acf1df3",
    "title": "안녕하세요. 자기소개 해주세요.",
    "created_at": "2026-04-10T09:37:57.789513",
    "updated_at": "2026-04-10T09:40:10.129003"
  },
  "messages": [
    {
      "type": "human",
      "content": "안녕하세요. 자기소개 해주세요."
    },
    {
      "type": "ai",
      "content": "...assistant response..."
    }
  ]
}
```

#### Title update behavior

If the conversation title is still auto-generated (`[YY/MM/DD] HH:MM`), the first sent message updates the title to:

- first 40 chars of the message content

---

## Message normalization behavior

Chat service only exposes messages whose `type` is:

- `human`
- `ai`

Other message types from Aegra/LangGraph are filtered out before returning to clients.

---

## Ownership rules

All conversation reads and writes are scoped by authenticated user.

A conversation lookup is valid only when both match:

- `conversation.id == {conversation_id}`
- `conversation.user_id == token.sub`

If not found, the service returns:

```json
{
  "detail": "Conversation not found"
}
```

---

## Example cURL

### Login via user-service

```bash
curl -X POST "http://localhost:9804/api/auth/login" \
  -H "Content-Type: application/json" \
  -H "X-Device-Id: local-doc-test" \
  --data '{"email":"chat.user@example.com","password":"example123"}'
```

### Create conversation

```bash
curl -X POST "http://localhost:9805/api/chat/conversations" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  --data '{}'
```

### Send message

```bash
curl -X POST "http://localhost:9805/api/chat/conversations/<CONVERSATION_ID>/messages" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  --data '{"content":"안녕하세요. 자기소개 해주세요."}'
```

### List conversations

```bash
curl "http://localhost:9805/api/chat/conversations" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

---

## Current constraints

- current scope is general Q&A only
- no disclosure-id / document-RAG flow yet
- frontend currently calls the service directly, not through gateway
- service assumes access tokens are issued by `dt-service-user`
