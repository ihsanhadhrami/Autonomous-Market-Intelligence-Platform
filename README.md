# Autonomous Market Intelligence Platform

AI-driven platform that continuously scrapes, extracts, and analyzes company and market data — turning raw web signals into structured insights, executive reports, and semantic search via LLMs + pgvector.

## What it does

1. Watches a configurable list of companies/topics across public sources (news, filings, blogs, job boards).
2. Scrapes and dedupes new content on a schedule (Celery + Redis).
3. Uses LLMs to extract structured facts and generate embeddings.
4. Stores everything in Postgres + pgvector for semantic search.
5. Serves reports, alerts, and a chat-over-research interface via a FastAPI backend and React frontend.

## Architecture

```
Sources → Scraping & scheduling → AI processing → Storage → App layer
(RSS,      (Playwright/BS4,        (extraction,     (Postgres +  (FastAPI +
 APIs,       Celery, Redis)         embeddings,       pgvector)    React,
 filings)                           analysis)                      alerts)
```

See `docs/architecture.md` for the full design writeup.

## Tech stack

- **Backend**: Python, FastAPI, SQLAlchemy, Alembic
- **Workers**: Celery, Redis
- **Scraping**: Playwright, BeautifulSoup
- **Database**: PostgreSQL + pgvector
- **AI**: OpenRouter, Claude, OpenAI (routed by task)
- **Frontend**: React / Next.js, TypeScript, Tailwind
- **Infra**: Docker, Railway / Cloudflare

## Local development

```bash
cp .env.example .env
docker compose up --build
```

API health check: `http://localhost:8000/health`

### Database migrations

Schema changes go through Alembic — never manual SQL against the running DB.

```bash
# apply all pending migrations
docker compose exec api alembic upgrade head

# generate a new migration after changing models in backend/app/models/
docker compose exec api alembic revision --autogenerate -m "describe the change"
```

### Ingestion / workers

`docker compose up` also starts a Celery `worker` and a `beat` scheduler. Beat
runs `dispatch_due_sources` every minute, which enqueues a `fetch_source` task
for each active source whose `fetch_interval_minutes` has elapsed. Each fetch
routes by source type (RSS/API → feed parser, WEB → BeautifulSoup or Playwright
when `requires_js_rendering` is set), content-hashes every item, and inserts
only unseen content — the dedup gate before any LLM work.

## Project status

Early build — see `docs/architecture.md` and the roadmap below for what's implemented vs. planned.

### Roadmap

- [x] Repo foundation (Docker Compose, FastAPI skeleton)
- [x] Database schema and migrations
- [x] Ingestion layer (scrapers + Celery tasks)
- [ ] AI processing layer (extraction + embeddings)
- [ ] Retrieval and API endpoints (search, reports, chat)
- [ ] Frontend dashboard
- [ ] Deployment
