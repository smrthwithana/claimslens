# Build 4 — RAG engine acceptance criteria

Build 4 is limited to chunking, provider-neutral embeddings, pgvector persistence, authorized retrieval, and source citations. It does not include claim assessment generation, LLM calls, autonomous decisions, or human review workflow.

- [x] Extracted document versions are split into bounded, deterministic, page-aware chunks.
- [x] Chunk records preserve document version, page number, ordinal, token estimate, and source metadata.
- [x] Embeddings are produced through a provider-neutral interface with explicit model and dimension configuration.
- [x] The local embedding implementation is deterministic and requires no external service or model download.
- [x] pgvector stores embeddings with the configured dimension and an index appropriate to the selected distance metric.
- [x] Chunking and embedding are idempotent for a document version and do not create duplicates.
- [x] Retrieval is authenticated, claim-scoped, bounded by configuration, and cannot cross ownership boundaries.
- [x] Retrieval results include ranked similarity scores and source citations with document, version, page, and chunk references.
- [x] Empty, oversized, and invalid retrieval queries return safe validation errors.
- [x] Migration, retrieval, authorization, regression, runtime, and security/dependency tests pass.
- [x] Docker Compose local startup and database readiness remain verified.
- [x] Build 4 evidence is recorded before Build 5 begins.

Build 4 is complete only when every checkbox has command/output evidence recorded below.

## Proposed implementation sequence

1. Add the `document_chunks` schema and pgvector index.
2. Implement page-aware bounded chunking and the embedding provider protocol.
3. Generate chunks/embeddings after successful document extraction with idempotent status handling.
4. Add a claim-scoped retrieval endpoint with citations and authorization tests.
5. Run security/dependency review, runtime checks, and the full containerized test suite.

## Verification evidence

Executed from the repository on 2026-12-17:

| Check | Command | Result |
|---|---|---|
| Migration and vector schema | `docker compose up -d --build`; `docker compose exec -T backend alembic current` | Passed: `0003_document_chunks (head)`; pgvector chunk table and HNSW cosine index applied. |
| Chunking, embeddings, retrieval authorization | Containerized `python -m pytest -q` with mounted `backend/tests` | Passed: 8 tests, including deterministic page-aware chunking, vector persistence, citation fields, claim isolation, and safe validation. One upstream Starlette deprecation warning remains. |
| Runtime black-box retrieval | Temporary Python 3.11 container used `http://backend:8000` for login, claim setup, pgvector chunk setup, retrieval, and cleanup | Passed: HTTP 200 with one ranked citation. Temporary user and claim data were removed. |
| Runtime and Compose | `docker compose config --quiet`; HTTP requests to `/health/live`, `/health/ready`, and frontend `/` | Passed: configuration valid and all endpoints returned HTTP 200. |
| Python dependency review | `python -m pip_audit --no-deps --disable-pip --vulnerability-service osv --timeout 10 --progress-spinner off --format columns -r backend/requirements.txt` in Python 3.11 verification environment | Passed: `No known vulnerabilities found`. |
| Frontend dependency review | `npm ci --dry-run`; `npm audit --omit=dev`; `npm run build` | Passed previously for the unchanged frontend: lockfile consistent, zero npm vulnerabilities, production build successful. |

Build 4 acceptance is complete. The local hash embedding provider is intentionally a deterministic development baseline; semantic model quality must be evaluated and approved before production use. Build 5 may begin under the approved sequence.
