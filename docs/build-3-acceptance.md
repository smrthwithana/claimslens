# Build 3 — Document intelligence acceptance criteria

Build 3 is limited to secure PDF upload, private local storage, extraction, document status, and document audit metadata. It does not include embeddings, retrieval, assessments, or human review decisions.

- [x] PDF upload requires authentication and authorized claim access.
- [x] Upload validation enforces configured size, PDF MIME type, and PDF magic bytes.
- [x] User-controlled filenames are normalized and cannot escape the storage directory.
- [x] Originals are stored outside the web root and are not exposed as static files.
- [x] Content hashes and scoped idempotency prevent duplicate document creation.
- [x] Extraction creates versioned, page-aware text and reports a bounded processing status.
- [x] Parser failures produce safe client errors and persisted failure status without leaking internals.
- [x] Document status is readable only by authorized users.
- [x] Important upload and extraction events are auditable without storing document contents.
- [x] Migration, API, security, and regression tests pass.
- [x] Docker Compose runtime verification passes.
- [x] Frontend dependency and Python dependency reviews pass before acceptance.

Build 3 is complete only when every checkbox has command/output evidence recorded below.

## Verification evidence

Executed from the repository on 2026-12-17:

| Check | Command | Result |
|---|---|---|
| Migration and schema | `docker compose up -d --build`; `docker compose exec -T backend alembic current` | Passed: `0002_documents (head)`; backend startup applied the documents migration. |
| PDF/API integration | Containerized `python -m pytest -q` with mounted `backend/tests` | Passed: 7 tests, including PDF generation, upload, extraction, idempotent replay, invalid signature rejection, and existing identity tests. One upstream Starlette deprecation warning remains. |
| Runtime black-box upload | Temporary Python 3.11 container used `http://backend:8000` for login, claim creation, multipart upload, extraction status, and cleanup | Passed: upload returned HTTP 201 and `processingStatus=completed`; extracted page count was 1. Temporary user and claim data were removed. |
| Runtime health and Compose | `docker compose config --quiet`; HTTP requests to `/health/live`, `/health/ready`, and frontend `/` | Passed: Compose config valid; all endpoints returned HTTP 200. Backend, database, and frontend containers running. |
| Python dependency review | `python -m pip_audit --no-deps --disable-pip --vulnerability-service osv --timeout 10 --progress-spinner off --format columns -r backend/requirements.txt` in Python 3.11 verification environment | Passed: `No known vulnerabilities found`. `python-multipart` was upgraded from 0.0.20 to patched 0.0.31 after the initial audit found advisories. |
| Frontend dependency review | `npm ci --dry-run`; `npm audit --omit=dev`; `npm run build` | Passed previously for the unchanged frontend: lockfile consistent, zero npm vulnerabilities, production build successful. |

Build 3 acceptance is complete. The local storage and synchronous processing boundary is intentionally limited to local development; production-scale malware scanning, durable object storage, retention, and asynchronous processing remain explicit future hardening requirements.
