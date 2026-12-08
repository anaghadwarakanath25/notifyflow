# ADR 001: Stack and layering

- Status: Accepted
- Date: 2026-12-08

## Context
notify_flow is a multi-channel notification platform. It needs async I/O (many slow provider calls), strong typing at boundaries, reliable persistence, and a structure where providers can be swapped without touching business logic. The project must be zero-cost and built in 8 weeks by a developer new to Python backend.

## Decision
- Python 3.12, FastAPI, Pydantic v2, pydantic-settings, httpx.
- PostgreSQL via SQLAlchemy 2.0 async (asyncpg), Alembic for migrations. Redis for queue transport, cache, and rate limiting.
- uv for packaging, Ruff and mypy strict for quality, pytest with testcontainers for tests.
- Hexagonal layering: `domain` (pure objects and rules, no I/O), `services` (use cases), `repositories` and `adapters` (I/O behind ports), `api` and `workers` (entry points). Dependencies point inward only.
- Pydantic at the boundary (requests, config). Plain dataclasses for domain objects.
- All tools are free and open source.

## Consequences
- Good: providers (SMTP, webhook, fake SMS) are swappable by writing a new adapter. Domain logic is unit-testable without a database.
- Good: types are checked from request to database.
- Cost: more files and indirection than a single-module app. Accepted because it is the point of the project.
- Cost: async SQLAlchemy has pitfalls (lazy loading, session lifecycle). Mitigated by one session per request and `expire_on_commit=False`.

## Alternatives considered
- Django plus DRF: batteries included, but sync-first and less explicit layering. Less useful for showing async design.
- Flask: lighter, but async and validation need more glue.
- Layered without ports: simpler, but provider swapping would leak into services.
