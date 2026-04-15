# Chat Service

`dt-service-chat` is the browser-facing chat backend for DARTOO.

It is responsible for:

- validating access tokens from `dt-service-user`
- storing conversation metadata in PostgreSQL
- relaying actual chat execution requests to `dt-service-aegra`

## Runtime role

This service is intended to be called by the frontend directly.

- base path: `/api/chat`
- auth: Bearer access token
- ownership: token `sub` claim is used as `user_id`

## Local setup

```bash
cp .env.example .env
```

Required values:

- `JWT_ACCESS_SECRET`
- `DATABASE_URL`
- `AEGRA_API_URL`

## Run locally

```bash
docker build -t dt-service-chat .
docker run --rm -p 8000:8000 --env-file .env dt-service-chat
```

Or run it through the project compose setup.

## API documentation

Detailed endpoint documentation is available in:

- `doc/api.md`

## Notes

- CORS is currently configured for local frontend development origins
- title defaults are generated in KST using `[YY/MM/DD] HH:MM`
- first message can replace the auto-generated default title
