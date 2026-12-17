# ADR-0001: Use a modular monolith

- Status: Accepted
- Date: 2026-12-16

## Decision

ClaimLens starts as a modular monolith with separate Next.js and FastAPI processes and PostgreSQL as the system of record.

## Rationale

It keeps local development and transactions simple while preserving clear boundaries. Redis, Celery, Kubernetes, and microservices are excluded until measurements demonstrate a concrete need.

## Consequence

Modules must have explicit responsibilities and interfaces so extraction is possible later if operational evidence justifies it.
