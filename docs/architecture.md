# ClaimLens AI — Initial Architecture

Status: baseline for Build 1, 2026-12-16

## Goals

ClaimLens AI analyses insurance claim documents, identifies inconsistencies and risk signals, and produces evidence-backed recommendations for a human claims reviewer. It never autonomously approves or rejects a claim.

## System shape

ClaimLens is a modular monolith with separately deployable frontend and backend processes and one PostgreSQL database with pgvector.

```text
Browser
  │ HTTPS / JSON API
  ▼
Next.js + React frontend
  │
  ▼
FastAPI backend
  ├── Identity and authorization
  ├── Claims and review workflow
  ├── Secure PDF ingestion
  ├── Text extraction and chunking
  ├── Retrieval and citation assembly
  ├── Provider-independent AI gateway
  ├── Audit events
  └── Database repositories and transactions
       │
       ▼
PostgreSQL + pgvector
```

Local development is provided through Docker Compose. The initial stack intentionally has no Redis, Celery, Kubernetes, or other infrastructure. Long-running processing may begin as bounded in-process work; a queue is an architectural change requiring measured evidence.

## Module responsibilities

- `identity`: authentication, password/session or token handling, roles, and ownership checks.
- `claims`: claim lifecycle, deterministic validation, assessment state, and review workflow.
- `documents`: upload validation, storage metadata, PDF extraction, and document status.
- `retrieval`: chunking, embeddings, vector search, source references, and evaluation hooks.
- `ai`: provider-neutral interfaces, prompt versions, schema validation, token/time limits, and uncertainty handling.
- `audit`: append-only records for important actions and AI outputs.
- `api`: HTTP contracts, request validation, response mapping, and error handling.

Business rules belong in backend services. UI components call contracts and render explicit idle, loading, success, and error states; they do not decide claim outcomes.

## Core invariants

1. An AI result is a recommendation, never an approval or rejection.
2. Consequential assessments require an authenticated Claims Reviewer or Admin decision.
3. Every supported answer includes source references or explicitly states that evidence is insufficient.
4. Structured model output is schema-validated before persistence or display.
5. Repeated client requests cannot create duplicate claims, documents, assessments, or review decisions.
6. Important state changes and AI outputs are auditable.
7. Users can access only records permitted by their role and ownership scope.

## Initial processing flow

1. A user creates or selects a claim.
2. The user uploads a PDF with an idempotency key.
3. The backend validates size, MIME type, PDF signature, ownership, and malware-scanning integration boundary.
4. Extraction creates versioned text and page-aware chunks.
5. Retrieval selects bounded evidence for an assessment request.
6. The AI gateway invokes a configured provider through a stable interface.
7. The response is validated, linked to retrieved evidence, assigned uncertainty, and stored with model/prompt versions.
8. A reviewer inspects the recommendation and evidence, then records a human decision and rationale.

## Non-functional targets for the first release

- All externally supplied data is validated at the boundary.
- Timeouts and bounded retries are configured, observable, and tested.
- No secret is committed to the repository.
- Local setup works through documented Docker Compose commands.
- Every build has explicit acceptance tests before the next build begins.

Open decisions: production deployment target, identity provider, object-storage provider, LLM provider, embedding model, and exact claim-domain policy rules.
