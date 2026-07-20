# CLAUDE.md

Instructions for Claude Code when working in this repo. Read this before making architectural changes, not just before writing code.

## Project

Autonomous Market Intelligence Platform — an AI-driven system that continuously scrapes, extracts, and analyzes company/market data, turning it into structured facts, executive reports, alerts, and semantic search over accumulated research.

Portfolio project. Code quality and clear architectural reasoning matter more than feature count. Prefer one deep, correctly-built vertical slice over broad shallow coverage.

## Architecture (do not deviate without discussion)

Pipeline: `Sources -> Scraping & scheduling -> AI processing -> Storage -> App layer`

- **Sources**: RSS feeds, public APIs (SEC EDGAR, job boards), permissive-`robots.txt` sites only. Never build scrapers for login-gated or anti-bot-protected sites — this is a deliberate scope boundary, not a gap to fix.
- **Scraping & scheduling**: Celery tasks on a schedule, Playwright for JS-heavy pages, BeautifulSoup for static pages. Every new document is content-hashed and checked against storage *before* any LLM call — skip unchanged content. This dedup step is the main cost control; do not remove or bypass it.
- **AI processing**: route by task cost — cheap/fast model for classification and dedup-adjacent decisions, stronger model for synthesis (SWOT, executive summaries). Structured extraction goes into a fixed Pydantic schema, not free-text. Every document also gets embedded for semantic search.
- **Storage**: PostgreSQL + pgvector. Do not introduce a separate vector DB (Pinecone, Weaviate, etc.) — one database is a deliberate choice at this scale.
- **App layer**: FastAPI (async, SQLAlchemy async engine) + React/Next.js frontend. Scheduled jobs generate reports and fire alerts; nothing user-facing should block on a scrape/LLM call directly — always go through Celery.

## Tech stack

Python 3.12, FastAPI, SQLAlchemy (async) + Alembic, Celery + Redis, Playwright + BeautifulSoup, PostgreSQL + pgvector, React/Next.js + TypeScript + Tailwind, Docker Compose for local dev.

## Conventions

- Backend code lives in `backend/app/`, organized by `api/`, `core/`, `models/`, `services/`, `workers/`.
- Settings are loaded via `pydantic-settings` from `.env` (see `.env.example`) — never hardcode secrets or config values.
- New DB schema changes go through Alembic migrations, never manual SQL against the running DB.
- Every Celery task should be idempotent and retry-safe — assume it can be run twice on the same input.
- LLM calls should go through a shared client/service abstraction (not scattered `httpx` calls), so model routing and fallback logic stay in one place as it's built out.
- Log structurally (not just `print`) around scrape, extraction, and LLM-call boundaries — this project's observability story matters for the portfolio writeup.

## Current status

See `README.md` roadmap checklist for what's built vs. planned. As of now: repo foundation, the database schema (SQLAlchemy models + Alembic migrations in `backend/app/models/`, `backend/alembic/`), and the ingestion layer (scrapers + Celery tasks in `backend/app/services/scraping/`, `backend/app/services/ingestion.py`, `backend/app/workers/`) are done. The AI processing layer (extraction + embeddings) is next.

Ingestion notes: `dispatch_due_sources` (Celery beat, every minute) fans out one `fetch_source` task per due source; fetching routes by `SourceType` and the `requires_js_rendering` flag; the content-hash dedup gate lives in `services/ingestion.py` (`ON CONFLICT DO NOTHING` on `uq_documents_source_content_hash`, so tasks are idempotent). Celery tasks use the NullPool `worker_session`, never the API's pooled engine. robots.txt is enforced (RFC 9309, fail-closed on 5xx) for WEB sources only.

## What not to do

- Don't add multi-tenant orgs/RBAC, CRM integration, or calendar integration — explicitly deferred to a later phase, not part of this build.
- Don't build scraping workarounds for bot-protected sites (proxies, CAPTCHA solving, etc.) — swap to an alternative source instead.
- Don't let the LLM write full executive reports freeform — reports are template-driven with LLM-filled sections, for reliability and cost control.
