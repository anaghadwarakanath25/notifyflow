# ADR 002: Arq as the job queue

- Status: Accepted
- Date: 2026-12-08

## Context
Notifications are sent by background workers. The API persists the notification and an outbox row in one transaction. A relay then moves work to a queue. The queue is only transport: PostgreSQL stays the source of truth, so a lost queue message can be re-enqueued from the outbox. We need an async-native worker, retries with delay, scheduled jobs, and no extra paid or heavy infrastructure. Redis is already in the stack.

## Decision
Use Arq (Redis-based, asyncio-native) as the single queue. Access it through a small port (`JobQueue`) so the queue can be replaced.

## Consequences
- Good: workers are async, so they share the event loop model used by the API and httpx provider calls.
- Good: no new infrastructure beyond Redis.
- Good: small codebase, easy to read and explain.
- Cost: smaller ecosystem and fewer built-in features than Celery (no canvas/workflows, limited monitoring tools). We build retry policy, DLQ, and replay ourselves, which is also the learning goal.
- Risk: Arq is lightly maintained. Verify its maintenance status before release. The port plus outbox makes a later swap contained to one adapter.
- Delivery is at-least-once, so consumers must be idempotent (see later ADR on delivery semantics).

## Alternatives considered
- Celery: most popular, but sync-first, async support is awkward, and it is heavy for this scope.
- Dramatiq: clean and reliable, but thread/process based, not asyncio-native.
- RabbitMQ: strong broker, but adds a new service to run and operate; routing features are not needed here.
- Postgres-only queue (`SKIP LOCKED`): viable and used for the outbox claim, but a dedicated Redis queue keeps delayed jobs and worker concurrency simpler.
