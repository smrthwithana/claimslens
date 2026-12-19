# Build 6 — Human review acceptance criteria

Build 6 is limited to reviewer queue visibility, human decisions, claim-state transitions, and audit history. It does not add new AI capabilities or permit AI-controlled decisions.

- [x] Review decisions are persisted with reviewer identity, assessment, decision, rationale, and timestamps.
- [x] Only Admin or Claims Reviewer users can submit decisions.
- [x] Decisions require a bounded rationale and use an explicit allowed decision set.
- [x] Review submissions are idempotent and cannot create duplicate decisions.
- [x] Concurrent or already-reviewed assessments return a safe conflict without overwriting the existing decision.
- [x] Human decisions transition claim state transactionally and increment the claim version.
- [x] AI assessment creation cannot transition claim state or create a review decision.
- [x] Reviewer queue and assessment/review reads enforce claim and role isolation.
- [x] Audit history records the human actor, decision, rationale metadata, and resulting claim state without secrets or document contents.
- [x] Minimal reviewer dashboard supports queue visibility and decision submission.
- [x] Migration, authorization, state-transition, idempotency, regression, runtime, and security/dependency tests pass.
- [x] Docker Compose local startup and database readiness remain verified.
- [x] Build 6 evidence is recorded before Build 7 begins.

Build 6 is complete only when every checkbox has command/output evidence recorded below.

## Proposed implementation sequence

1. Add review-decision migration, model, and state constraints.
2. Implement transactional decision service and reviewer queue API.
3. Add audit-history API and minimal frontend dashboard.
4. Add authorization, concurrency, idempotency, and regression tests.
5. Run security/dependency review, runtime checks, and the full containerized suite.

## Verification evidence

Executed from the repository on 2026-12-19:

| Check | Command | Result |
|---|---|---|
| Review schema and migration | `docker compose up -d --build`; `docker compose exec -T backend alembic current` | Passed: `0005_human_review (head)`; review decisions and expanded claim states applied. |
| Review regression tests | Containerized `python -m pytest -q` with mounted `backend/tests` | Passed: 10 tests, including reviewer queue, human decision persistence, claim state/version transition, replay, conflict protection, role/ownership checks, and audit history. One upstream Starlette deprecation warning remains. |
| Runtime black-box review | Temporary Python 3.11 container used `http://backend:8000` for login, claim/assessment setup, human decision submission, audit read, and cleanup | Passed: HTTP 201 human decision and audit history containing 3 events. Temporary user and claim data were removed. |
| Dashboard and frontend | `npm run build`; Compose frontend rebuild; HTTP request to `http://localhost:3000/` | Passed: Next.js production build successful and dashboard served HTTP 200. The dashboard provides login, reviewer queue, decision selection, rationale entry, and sign-out. |
| Browser/API boundary | CORS preflight `OPTIONS /api/v1/reviewer/queue` with `Origin: http://localhost:3000` | Passed: HTTP 200 with `Access-Control-Allow-Origin: http://localhost:3000`. |
| Runtime and Compose | `docker compose config --quiet`; requests to `/health/live` and `/health/ready` | Passed: configuration valid; both backend health endpoints returned HTTP 200; stack running. |
| Python dependency review | `python -m pip_audit --no-deps --disable-pip --vulnerability-service osv --timeout 10 --progress-spinner off --format columns -r backend/requirements.txt` in Python 3.11 verification environment | Passed: `No known vulnerabilities found`. |
| Frontend dependency review | `npm ci --dry-run`; `npm audit --omit=dev`; `npm run build` from `frontend/` | Passed: lockfile consistent, zero npm vulnerabilities, production build successful. |

Build 6 acceptance is complete. Human review is the only path that transitions claim state. Build 7 may begin under the approved sequence.
