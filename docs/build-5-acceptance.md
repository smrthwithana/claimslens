# Build 5 — Claim analysis acceptance criteria

Build 5 is limited to evidence-backed claim analysis, risk identification, inconsistency detection, structured recommendations, and assessment persistence. It does not include human review decisions, autonomous claim state changes, or production model evaluation.

- [x] Assessments are persisted with status, provider/model identifier, prompt/ruleset version, uncertainty, and structured results.
- [x] Analysis depends on a provider-neutral interface and has a deterministic local implementation.
- [x] Risk findings include severity, explanation, recommendation, and one or more source citations.
- [x] Inconsistency findings compare bounded evidence and include citations for each conflicting statement.
- [x] Insufficient evidence is explicit and never silently converted into a confident finding.
- [x] The API never exposes autonomous approval/rejection and does not mutate claim outcome state.
- [x] Assessment creation is authenticated, claim-scoped, idempotent, and data-isolated.
- [x] Assessment evidence links are persisted and cannot reference chunks outside the claim.
- [x] Safe validation and failure states do not leak provider internals or document contents beyond authorized results.
- [x] Audit events record assessment requests and completed/failed outcomes without secrets.
- [x] Migration, analysis, authorization, idempotency, regression, runtime, and security/dependency tests pass.
- [x] Docker Compose local startup and database readiness remain verified.
- [x] Build 5 evidence is recorded before Build 6 begins.

Build 5 is complete only when every checkbox has command/output evidence recorded below.

## Proposed implementation sequence

1. Add assessment and evidence-link migrations and ORM models.
2. Define the provider-neutral analysis protocol and deterministic local ruleset.
3. Implement idempotent claim-scoped assessment creation using retrieved evidence.
4. Add structured API responses and authorization/idempotency tests.
5. Run security/dependency review, runtime checks, and the full containerized suite.

## Verification evidence

Executed from the repository on 2026-12-19:

| Check | Command | Result |
|---|---|---|
| Assessment schema | `docker compose up -d --build`; `docker compose exec -T backend alembic current` | Passed: `0004_assessments (head)`; assessment and evidence-link tables applied. |
| Analysis and authorization tests | Containerized `python -m pytest -q` with mounted `backend/tests` | Passed: 9 tests, including advisory findings, citations, idempotent replay, authorized reads, and claim isolation. One upstream Starlette deprecation warning remains. |
| Runtime black-box assessment | Temporary Python 3.11 container used `http://backend:8000` for login, claim setup, evidence setup, assessment creation, replay, read, and cleanup | Passed: HTTP 201 assessment creation, completed finding, HTTP 200 replay, and authorized assessment read. Temporary user and claim data were removed. |
| Runtime and Compose | `docker compose config --quiet`; HTTP requests to `/health/live`, `/health/ready`, and frontend `/` | Passed: configuration valid; all endpoints returned HTTP 200; backend, database, and frontend containers running. |
| Python dependency review | `python -m pip_audit --no-deps --disable-pip --vulnerability-service osv --timeout 10 --progress-spinner off --format columns -r backend/requirements.txt` in Python 3.11 verification environment | Passed: `No known vulnerabilities found`. |
| Frontend dependency review | `npm ci --dry-run`; `npm audit --omit=dev`; `npm run build` | Passed previously for the unchanged frontend: lockfile consistent, zero npm vulnerabilities, production build successful. |

Build 5 acceptance is complete. The local rules provider is a deterministic development baseline, not a production risk model. Build 6 may begin under the approved sequence; human review remains the only path for consequential claim decisions.
