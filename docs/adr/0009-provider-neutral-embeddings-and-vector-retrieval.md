# ADR-0009: Provider-neutral embeddings and pgvector retrieval

## Status

Accepted for Build 4 local development

## Decision

The retrieval module depends on an `EmbeddingProvider` protocol rather than a vendor SDK. Build 4 ships a deterministic local feature-hashing provider with a configurable 384-dimensional vector. It is used to make local development, tests, and citations reproducible without downloading a model or requiring an external API. A production-quality model provider can be added behind the same protocol later.

Extracted PDF text is split into bounded, page-aware chunks. Each chunk stores its document version, page number, ordinal, text, token estimate, embedding model identifier, and vector in PostgreSQL/pgvector. Retrieval is always scoped through an authorized claim and returns ranked chunks with document/version/page/ordinal citations. Similarity scores and the embedding model identifier are returned for traceability.

## Context

The project requires provider-independent AI and local-first development. A model download or hosted embedding API would add an external runtime dependency before the retrieval contract is proven. The local provider is a deterministic engineering baseline, not a claim that feature hashing has production semantic quality.

## Consequences

- Tests do not depend on network access, credentials, model downloads, or a third-party provider.
- pgvector remains the system of record for retrieval and supports a later model migration through a new model identifier and re-embedding migration.
- Local retrieval quality is lexical rather than semantic and must be evaluated before production use.
- Embedding dimension and model identifier are explicit configuration, not hidden constants.
