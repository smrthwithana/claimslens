# ADR-0004: Local-first development with minimal infrastructure

- Status: Accepted
- Date: 2026-12-16

## Decision

The complete initial application must run locally through documented commands or Docker Compose. The initial infrastructure is limited to frontend, backend, PostgreSQL, and pgvector.

## Rationale

Local reproducibility reduces setup friction and prevents infrastructure complexity from preceding demonstrated requirements.

## Consequence

Long-running work begins with bounded, observable application processing. Introducing a queue, worker, cache, or orchestration layer requires measurements, an ADR, migration impact analysis, and updated tests.
