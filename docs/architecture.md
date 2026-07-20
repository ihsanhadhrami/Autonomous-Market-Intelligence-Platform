# Architecture

## Pipeline

Sources -> Scraping & scheduling -> AI processing -> Storage -> App layer

1. **Sources**: RSS feeds, public APIs (e.g. SEC EDGAR), permissive-`robots.txt` sites. Gated/anti-bot sites are intentionally out of scope — reliability and legality over coverage.
2. **Scraping & scheduling**: Celery tasks on a schedule, Playwright for JS-heavy pages, BeautifulSoup for static pages. Content is hashed before any LLM call; unchanged content is skipped.
3. **AI processing**: cheap/fast model for classification and dedup, stronger model for synthesis (SWOT, summaries). Structured extraction into a fixed schema, plus embeddings for semantic search.
4. **Storage**: Postgres + pgvector. One database for structured facts and embeddings — no separate vector DB needed at this scale.
5. **App layer**: FastAPI serves the API; React/Next.js is the dashboard, report viewer, and chat-over-research UI. Scheduled jobs generate reports and fire alerts.

## Why these choices

- **Postgres + pgvector over a dedicated vector DB**: one database to operate and back up; avoids adding infra the project doesn't need yet.
- **Celery + Redis over cron scripts**: retries, rate limiting, and horizontal scaling of workers come for free.
- **Content-hash dedup before LLM calls**: this is the main cost control — cost scales with *new* information, not total pages watched.

## Known limits

- Scraping is bottlenecked by anti-bot friction, not compute. This is treated as a source-selection (governance) problem, not something to engineer around.
- Single-tenant for now; multi-tenant orgs/RBAC are a deliberate v2 item, not missing by accident.
