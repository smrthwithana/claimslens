# ADR-0008: Local PDF storage and bounded in-process processing

## Status

Accepted for Build 3 local development

## Decision

Build 3 stores uploaded PDF originals and extracted text in a private local storage directory mounted into the backend container. The database stores metadata, content hashes, processing status, and storage references. PDF extraction runs as bounded in-process work during the upload request; no Redis, Celery, object-storage service, or malware-scanning service is introduced yet.

The upload boundary enforces an allowlisted PDF content type, a PDF magic-byte signature, a configurable maximum size, normalized filenames, authenticated claim ownership/role access, and an idempotency key. Originals are never served directly as static files. Extraction creates a versioned record with page-aware text and records failures without exposing parser details to clients.

## Context

The approved architecture prioritizes local Docker Compose development and minimal infrastructure. Build 3 needs deterministic PDF ingestion before retrieval and AI work can begin. A future deployment may replace local storage and in-process work with object storage, scanning, or a queue behind stable interfaces.

## Consequences

- Local development remains one-command reproducible.
- Upload processing is bounded and observable, but not intended for large or long-running production workloads.
- Storage and extraction implementations remain replaceable through document service boundaries.
- A production deployment must add malware scanning, durable object storage, retention controls, and measured asynchronous processing before accepting untrusted documents at scale.
