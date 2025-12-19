# Backend RAG Chatbot

Backend-only Django REST API implementing JWT auth, chat history, and a lightweight RAG pipeline with scheduled housekeeping tasks. Generation is backed by Gemini (default: `gemini-2.5-flash`) or OpenAI if configured; otherwise a deterministic RAG-only fallback is returned.

## Features
- JWT authentication (signup/login) using Django REST Framework + SimpleJWT.
- Chat sessions with per-message history persisted to SQLite by default.
- RAG pipeline: deterministic hash embeddings, FAISS similarity search over stored documents, Gemini (default) or OpenAI for generation, with deterministic fallback when models are unavailable.
- Background jobs via APScheduler: daily cleanup of sessions older than 30 days, delayed verification email stub after signup.
- Seed command for demo documents and a Postman collection for quick exploration.

## Setup
1. Create env file: copy `.env.example` to `.env` and set values:
  - `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`
  - `GEMINI_API_KEY` (required for model responses), `GEMINI_MODEL` (default `gemini-2.5-flash` per this key’s available models)
  - Optional: `OPENAI_API_KEY`, `OPENAI_MODEL`
  - `CHAT_HISTORY_RETENTION_DAYS`, `EMAIL_VERIFICATION_DELAY_SECONDS`
2. Install dependencies: `pip install -r requirements.txt`.
3. Apply migrations: `python manage.py migrate`.
4. (Optional) Seed demo docs: `python manage.py seed_documents`.
5. Run server: `python manage.py runserver` (ensure only one runserver instance is running to avoid SQLite locks).

## API Endpoints
- POST /api/signup → create user, returns access/refresh tokens.
- POST /api/login → JWT tokens via email or username.
- POST /api/chat → send `message` (and optional `session_id`); returns assistant reply and context.
- GET /api/chat-history → all sessions + messages for the authenticated user.

Example chat request:
```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"message":"How do I log in?"}'
```

## Background Tasks
- Scheduler starts with the app (see [chat/apps.py](chat/apps.py)).
- Cleanup job: purges sessions older than 30 days (configurable via `CHAT_HISTORY_RETENTION_DAYS`).
- Verification email stub: scheduled a few seconds after signup (`EMAIL_VERIFICATION_DELAY_SECONDS`).

## Testing
- Run unit tests: `python manage.py test`.
- Postman collection: [docs/postman_collection.json](docs/postman_collection.json).

## Design Notes (Interview Q&A)
- RAG integration: documents in [chat.models.Document](chat/models.py#L1) store content + embeddings; queries are embedded with a hashing trick and searched via FAISS ([chat/rag.py](chat/rag.py)). Retrieved snippets are passed to the generator (Gemini → OpenAI → fallback) for grounded replies.
- Data model: sessions/messages split ([chat/models.py](chat/models.py#L14-L39)) to keep histories grouped and purgeable while documents remain shareable.
- JWT auth: SimpleJWT with custom login accepting email or username; passwords hashed by Django; tokens issued per-user ([chat/views.py](chat/views.py#L33-L60)).
- Response generation: Gemini via `google.genai` if `GEMINI_API_KEY` is set (default model `gemini-2.5-flash`); otherwise OpenAI if `OPENAI_API_KEY` is set; otherwise deterministic fallback with retrieved context ([chat/rag.py](chat/rag.py)).
- Background scheduling: APScheduler starts once via app config; daily cleanup and signup verification job scheduled programmatically ([chat/tasks.py](chat/tasks.py)).
- Testing: API flow covered in [chat/tests.py](chat/tests.py) (signup/login/chat/history). Manual latency checks can be done by timing /api/chat responses.
- External services: Gemini (default) and optional OpenAI for generation; FAISS for similarity search; storage is SQLite by default but can switch to PostgreSQL by editing [backend/settings.py](backend/settings.py#L63-L75).
- Future expansion: swap hashing embedder with real model, stream responses, add multi-user shared sessions, and hook live document ingestion that rebuilds the FAISS index incrementally.

## Project Structure
- [backend/settings.py](backend/settings.py) – core settings, REST/JWT config.
- [chat/views.py](chat/views.py) – API endpoints.
- [chat/rag.py](chat/rag.py) – retrieval + generation logic.
- [chat/tasks.py](chat/tasks.py) – scheduled jobs.
- [chat/management/commands/seed_documents.py](chat/management/commands/seed_documents.py) – seed data.
