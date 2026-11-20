# notify_flow: Project Context

## Goal

Build a Python backend project to strengthen backend development skills and stand out as a top 1% portfolio project, raising selection chances. Use industry-standard backend concepts and the best practices top engineers follow.

Hard constraints:

- **Fixed 8 weeks.** No extension. If behind, cut by the "Cut order" below, never by skipping tests, docs, or teaching.
- **Zero cost.** Every library, tool, service, and hosting option must be free (open source or permanent free tier). No paid API keys, no credit-card-gated services.
- **Learner is new to Python backend.** Every concept is taught BEFORE any code is written for it (see "Learning Protocol").

## Role for Claude

Act as an experienced Python backend engineer (10+ years) AND patient teacher. Direct, practical, copy-paste-ready. Be concise. Accept brief, iterative corrections.

## Learning Protocol (applies to every concept)

Order is always: **Teach -> Check -> Build -> Review**.

1. **Teach** (before any code), per concept:
   - Problem it solves (why it exists)
   - Minimal runnable Python example (under 30 lines)
   - Common pitfalls
   - How it appears in notify_flow
2. **Check:** 3 short questions. Learner answers. Claude corrects gaps. Build does not start until learner can explain the concept in own words.
3. **Build:** learner implements in the repo with Claude guiding. Small commits, conventional commit messages.
4. **Review:** Claude reviews the diff, names tradeoffs, gives 1-2 likely interview questions on it.

Rules:

- No code for a topic until its Teach + Check are done.
- Each week starts with a lesson block and ends with a "Done when" gate. Do not start next week until gate passes.

## Working Idea

notify_flow: a multi-channel notification platform (email, SMS, push, webhook, in-app).

### Free-only constraint: how channels work

- **Email:** SMTP adapter against Mailpit (free local fake SMTP inbox). Same adapter works with any real SMTP later.
- **Webhook:** real adapter, tested against a local receiver service in docker-compose.
- **SMS, push, in-app:** adapters implement the same port; SMS and push use fake/sandbox providers that simulate latency, failures, and callbacks. In-app = stored in DB, fetched via API (and SSE/WebSocket optional).
- Real paid providers (SES, Twilio) are NOT used. README states this honestly and shows that swapping a provider = new adapter only.

### Stack (decided, all free)

- Language/web: Python 3.12, FastAPI, Pydantic v2, pydantic-settings, httpx
- Packaging: uv, pyproject.toml
- Data: SQLAlchemy 2.0 (async, asyncpg), Alembic, PostgreSQL, Redis
- Jobs: **Arq** (Redis-based async worker) as the single queue choice; ADR explains why not Celery/Dramatiq/RabbitMQ
- Security libs: PyJWT, argon2-cffi
- Templates: Jinja2 (SandboxedEnvironment)
- Scheduling: croniter (cron parsing) + own scheduler loop
- Infra: Docker, docker-compose, GitHub Actions (free for public repos)
- Testing: pytest, pytest-asyncio, testcontainers, Hypothesis, Locust (k6 optional)
- Quality: Ruff, mypy (strict), pre-commit
- Security scanning: pip-audit, Trivy, Syft (SBOM), Bandit
- Observability: structlog, OpenTelemetry, Prometheus, Grafana OSS, Jaeger (traces), all via docker-compose
- Deploy: docker-compose on any free VM or local; verify current free-tier terms before relying on any host. Demo can be a recorded video if no free host.

### Core features

1. POST /v1/notifications (validate, persist, enqueue via outbox, return 202)
2. Versioned templates (Jinja2 sandboxed, localization)
3. User preferences (channels, quiet hours with timezones, categories)
4. Scheduled and recurring notifications
5. Bulk fan-out in chunks
6. Delivery tracking with status webhooks (outbound, HMAC-signed)
7. Provider adapters with fallback (SMTP/Mailpit, webhook, fake SMS, fake push)
8. Suppression list, unsubscribe, bounce/complaint handling
9. Per-tenant quotas and fairness

### Backend concepts to implement

- Architecture: hexagonal layering (ports/adapters), dependency injection, repository and unit-of-work, transactional outbox + relay, event-driven design
- Reliability: idempotency keys, at-least-once delivery with consumer idempotency, retries with backoff and jitter, dead-letter queue, circuit breaker, timeouts, graceful shutdown, notification state machine, job claiming with `SELECT ... FOR UPDATE SKIP LOCKED`
- Performance: async I/O, connection pooling, Redis caching with invalidation, rate limiting (token bucket / sliding window via Redis Lua), cursor pagination, indexing + `EXPLAIN ANALYZE`, table partitioning, backpressure
- Security: JWT + refresh token rotation, hashed scoped API keys, RBAC, multi-tenancy (tenant_id isolation), HMAC-signed outbound webhooks, inbound callback signature verification, SSRF protection, Jinja sandbox, secrets via env/config, OWASP API Top 10 review, dependency + container scanning, SBOM
- Observability: structured logs with trace/request IDs, metrics, distributed tracing, health/readiness endpoints, SLOs + alert rules
- Quality: unit, integration, contract, property-based, chaos/failure-injection, and load tests; CI/CD; zero-downtime migrations (expand/contract); OpenAPI docs; RFC 7807 errors

### Repo structure

src/notify_flow/{api,core,domain,services,repositories,adapters,workers,db}, tests/{unit,integration,contract,chaos,load}, docs/ (architecture, ADRs, runbook, learning, benchmarks), docker/, .github/workflows/, Makefile, pyproject.toml

### Roadmap (8 weeks, Learn -> Build -> Gate)

Time split per week: about 35% learn + check, 55% build, 10% docs/notes.

**Week 1: Python foundations + skeleton**

- Learn: Python env with uv, type hints, dataclasses vs Pydantic, async/await and the event loop, FastAPI request lifecycle, `Depends` (DI), pydantic-settings config, Docker + compose, pytest basics, SQLAlchemy 2.0 async sessions, Alembic migrations, structured logging
- Build: repo skeleton, config, docker-compose (Postgres, Redis, Mailpit), CI (lint, mypy, tests), pre-commit, first migration, /health and /ready, structlog with request IDs, RFC 7807 error handler
- Gate: `make up` boots everything; CI green; 1 test hits DB via testcontainers; learner explains event loop, `Depends`, and a session lifecycle unprompted
- ADRs: 001 stack and layering, 002 why Arq

**Week 2: Auth, tenants, templates**

- Learn: password hashing (argon2), JWT access + refresh rotation, API keys (hash at rest, scopes), RBAC, multi-tenancy patterns, repository + unit-of-work, Jinja2 sandbox and template injection, template versioning, localization basics
- Build: tenants, users, auth endpoints, scoped API keys, RBAC dependency, templates CRUD with versions + locales, tenant isolation on every query
- Gate: cross-tenant access tests all fail correctly; template injection test blocked; refresh token reuse detected
- ADRs: 003 tenancy model, 004 token strategy

**Week 3: Send path (API -> outbox -> worker -> provider)**

- Learn: 202 Accepted semantics, dual-write problem, transactional outbox + relay options (polling vs LISTEN/NOTIFY vs CDC), at-least-once delivery, ports/adapters, state machines, Arq basics, `SKIP LOCKED`
- Build: POST /v1/notifications, outbox table + relay, worker, notification state machine, SMTP adapter (Mailpit), webhook adapter
- Gate: send email, see it in Mailpit; kill relay mid-run, no message lost; state transitions enforced
- ADRs: 005 outbox relay choice, 006 delivery semantics

**Week 4: Reliability + delivery tracking**

- Learn: idempotency keys (request + consumer side), retry strategies (exponential backoff + jitter), dead-letter queues, circuit breaker states, timeouts, graceful shutdown, HMAC signing, SSRF risks, webhook retry design
- Build: idempotency middleware, retry + DLQ + replay endpoint, circuit breaker per provider, timeouts everywhere, graceful worker shutdown, delivery status tracking, outbound status webhooks (HMAC-signed, SSRF-safe), Hypothesis tests for state machine
- Gate: duplicate request returns same result; provider outage opens breaker and recovers; DLQ replay works; webhook to private IP rejected
- ADRs: 007 retry/DLQ policy, 008 webhook security

**Week 5: Preferences, scheduling, limits, fallback**

- Learn: time zones and quiet hours, scheduling designs (polling vs delayed queue), cron/recurrence, rate limiting algorithms (token bucket vs sliding window), Redis Lua atomicity, provider fallback strategy, suppression and unsubscribe, bounce/complaint handling
- Build: preferences API + enforcement, quiet hours, scheduled + recurring notifications, Redis rate limiter (per tenant and per key), provider fallback chain, suppression list, unsubscribe link, simulated bounce callbacks (signature verified)
- Gate: quiet-hours notification deferred correctly across time zones; limiter holds under concurrency test; suppressed address never sent
- ADRs: 009 scheduler design, 010 rate limiter algorithm

**Week 6: Scale and data**

- Learn: bulk fan-out and chunking, backpressure, fairness across tenants, Redis caching + invalidation, cursor vs offset pagination, indexes and `EXPLAIN ANALYZE`, range partitioning, expand/contract migrations
- Build: bulk send in chunks, per-tenant quotas + fair scheduling, template/preference caching, cursor pagination, index tuning with before/after plans, monthly partitioned notifications table, one real zero-downtime migration
- Gate: 100k-recipient bulk job completes without starving a small tenant; query plans documented; partition migration applied with no downtime
- ADRs: 011 fan-out + fairness, 012 partitioning

**Week 7: Observability, security audit, proof**

- Learn: metrics vs logs vs traces, RED/USE, SLOs and alerting, OpenTelemetry basics, load testing methodology, chaos testing, OWASP API Top 10, supply-chain scanning
- Build: OTel traces across API -> outbox -> worker, Prometheus metrics, Grafana dashboards, SLO definitions + alert rules, Locust load tests, chaos tests (kill worker, DB down, provider 500s), OWASP checklist pass, pip-audit + Trivy + Bandit in CI, SBOM
- Gate: dashboard shows full request trace; published p50/p95/p99 and throughput; chaos run recovers with zero lost notifications; scans clean or documented
- ADRs: 013 SLOs, 014 observability stack

**Week 8: Polish and ship**

- Learn: writing for reviewers, ADR quality, README structure, demo scripting
- Build: README (architecture diagram, 3-command quickstart, benchmark table, honest limitations), finalize ADRs and runbook, OpenAPI cleanup, clean git history, demo video (failure-injection walkthrough), deploy or recorded demo, release tag
- Gate: fresh clone runs by following README only; every ADR and learning note complete; learner can whiteboard the architecture and defend every tradeoff

### Cut order if behind (never cut tests, docs, or teaching)

1. Real-time extras (SSE/WebSocket for in-app)
2. Recurring schedules (keep one-shot scheduled)
3. Partitioning (keep documented plan + index tuning)
4. Localization beyond 2 locales
5. Fake push provider (keep fake SMS)

### Standout elements

ADRs (14 planned), published load-test numbers, failure-injection demo, one-command quickstart, clean git history with conventional commits, `docs/learning` notes, honest limitations section.

## Decisions Made

- Timeline fixed at 8 weeks
- All external libraries and tools must be free of cost
- Experience level: new to Python backend; concepts taught before coding (Learning Protocol)
- Queue: Arq on Redis; DB: PostgreSQL; web: FastAPI; email testing: Mailpit
- Providers: fake/sandbox for SMS and push; real adapters only where free (SMTP, webhook)

## Progress Log

### Day 1 (2026-10-29): Week 1 start

- Lesson 1 done: uv, pyproject.toml, uv.lock, .venv, src/ layout
- Repo created at D:\Notify_flow (Windows, PowerShell, no brace expansion)
- Dependencies added with uv (fastapi 0.162.0 confirmed working)
- Folder skeleton created per repo structure (src/notify_flow/{api,core,domain,services,repositories,adapters,workers,db} with **init**.py, tests/{unit,integration,contract,chaos,load}, docs/{adr,learning}, docker, .github/workflows)
- .gitignore added
- First commit: "chore: initialize project skeleton with uv"
- Pushed to GitHub repo "notifyflow" (branch main)

### Day 2 (2026-10-30): Week 1, Lesson 2 (type hints, dataclass vs Pydantic)

- Lesson 2 done: type hints, dataclass for internal domain objects, Pydantic for boundary data
- Created src/notify_flow/domain/notification.py (Channel StrEnum, frozen Notification dataclass)
- Created src/notify_flow/api/schemas.py (SendNotificationRequest, Pydantic)
- Created tests/unit/test_schemas.py: 3 tests pass
- mypy --strict passes; demonstrated mypy catching a wrong-type bug, then removed it
- Found uv init had set Python 3.14. Fixed: requires-python >=3.12, pinned 3.12.16, venv rebuilt
- Added tool config in pyproject.toml: ruff (py312, line-length 100), mypy strict, pytest asyncio settings
- Found missing deps after rebuild (uvicorn, httpx, pydantic-settings, structlog, asyncpg, alembic); add command given, verify import check prints ok
- UV_LINK_MODE=copy set to silence hardlink warning (project on D:, cache on C:)

### Day 3 (2026-10-31): Week 1, Lesson 3 (async/await, event loop)

- Lesson 3 done: coroutines, await, event loop, asyncio.gather, blocking-call pitfall
- Check questions skipped by learner choice. Still owed: explain coroutine without await, why time.sleep hurts other users, why gather is faster on one thread
- Created tests/unit/test_async_basics.py (5 tests: coroutine object, sequential vs gather timing, heartbeat test showing blocking call freezes loop)
- Created docs/learning/examples/async_demo.py (sequential ~2s vs gather ~1s)
- Fixed tests/unit/test_schemas.py to use model_validate with raw dicts (removed type: ignore)
- mypy now runs on src and tests (`uv run mypy src tests`)
- Ruff ASYNC251 silenced with noqa on the one intentional time.sleep in the test
- Lesson: gather returns list at runtime, typeshed says tuple; use list(results) in asserts
- Housekeeping commits: pin python 3.12 + lockfile, ruff format on src
- notify_flow_context.md kept out of repo via .git/info/exclude
- Status: 8 tests pass; next is Lesson 4 (FastAPI request lifecycle + Depends)

### Day 4 (2026-11-17): Week 1, Lesson 4 (FastAPI request lifecycle + Depends)

- Lesson 4 done: request lifecycle, Depends, yield deps, dependency_overrides
- Check questions still owed (Day 3 three + Day 4 three), learner answers later
- Created core/config.py (Settings, lru_cache get_settings), api/deps.py (SettingsDep), api/health.py (/health), main.py (create_app)
- Created tests/unit/test_health.py (ok, settings override, 405)
- Fixed Pylance "import fastapi couldn't be resolved": select .venv interpreter
- Status: next is Day 5 (SQLAlchemy 2.0 async sessions) after checks answered

## important decision

caveman mode should always be activated

- No learning notes committed to the repo. Lesson notes live only in this context file. docs/learning holds only runnable examples if any.

- Applies to chat replies. Code, commits, PRs, ADRs, README, and docs are written in normal clear English.
- When teaching a concept, clarity beats compression (drop caveman briefly if it risks confusion, then resume).
