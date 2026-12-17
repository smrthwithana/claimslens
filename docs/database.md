# ClaimLens AI — Initial Database Design

PostgreSQL is the system of record. Schema changes are migration-based. Application writes occur through transaction-aware services and repositories; direct uncontrolled writes are not permitted.

## Entities

### `users`

`id` UUID primary key, `email` unique and normalized, `password_hash` or external identity reference, `is_active`, timestamps.

### `roles`

`id` UUID primary key, `name` unique. Initial values: `admin`, `claims_reviewer`.

### `user_roles`

Composite primary key `(user_id, role_id)` with foreign keys to `users` and `roles`.

### `sessions`

`id` UUID primary key, `user_id` foreign key, `token_hash` unique, `expires_at`, `revoked_at`, and timestamps. Raw session tokens are never persisted.

### `claims`

`id` UUID primary key, `claim_number` unique, `owner_user_id` foreign key, lifecycle status, timestamps, and optimistic-lock version. A claim cannot be approved or rejected by an AI process.

### `documents`

`id` UUID primary key, `claim_id` foreign key, original filename, content type, byte size, content hash, storage reference, processing status, failure reason, and timestamps. A uniqueness constraint on `(claim_id, content_hash)` prevents duplicate uploads of the same content.

### `document_versions`

`id` UUID primary key, `document_id` foreign key, extractor version, extracted text reference, page count, and timestamps. Original files and extracted text are versioned rather than silently overwritten.

### `document_chunks`

`id` UUID primary key, `document_version_id` foreign key, page number, ordinal, text, token estimate, embedding model identifier, and `embedding vector(...)`. Unique `(document_version_id, ordinal)` prevents duplicate chunks. The vector dimension is selected with the embedding model and documented in configuration/migrations. Retrieval is always scoped through the owning claim.

### `assessments`

`id` UUID primary key, `claim_id` foreign key, status, request idempotency key, model identifier, prompt version, retrieval configuration, confidence/uncertainty fields, structured result JSON, failure reason, and timestamps. Unique `(claim_id, request_idempotency_key)` prevents duplicate assessment requests.

### `assessment_evidence`

Join table linking assessments to document chunks, with rank, similarity score, and citation label. Foreign keys prevent orphaned evidence.

### `review_decisions`

`id` UUID primary key, `assessment_id` foreign key, reviewer user foreign key, decision enum, rationale, and timestamps. Unique `(assessment_id, reviewer_user_id)` initially prevents accidental duplicate decisions; revisions are represented as new audited events if later required.

### `audit_events`

Append-oriented event record containing actor, action, entity type/id, request id, sanitized metadata, and timestamp. Sensitive document content and secrets are excluded.

## Integrity and concurrency

- Foreign keys, unique constraints, enums/check constraints, and non-null constraints enforce core invariants.
- Transactions cover state transitions and their audit events.
- Assessment and review transitions use optimistic locking and valid-state checks.
- Idempotency keys are scoped to the authenticated actor and operation.
- Indexes cover claim ownership, document status, assessment status, audit entity lookup, and vector retrieval.
- Soft deletion or retention behavior remains an explicit policy decision; records must not be physically removed casually.

## Migration/testing requirements

Every schema change is a reversible, reviewed migration where practical. Database tests must cover foreign keys, uniqueness, transaction rollback, concurrent state transitions, and pgvector retrieval queries.
