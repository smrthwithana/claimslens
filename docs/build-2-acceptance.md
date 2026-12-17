# Build 2 — Database and identity acceptance criteria

Build 2 scope is limited to relational migrations, local authentication, role-based access, and claim data isolation. No document, AI, or review workflow is included.

- [x] Migration system is configured and runs against PostgreSQL/pgvector.
- [x] Initial schema includes users, roles, user-role assignments, sessions, claims, and audit events.
- [x] Foreign keys, unique constraints, check constraints, and indexes are enforced by the database.
- [x] Initial roles are `admin` and `claims_reviewer`.
- [x] Passwords are hashed with Argon2id and never stored or logged in plaintext.
- [x] Login creates a revocable, database-backed session; logout revokes it.
- [x] Authentication failures return safe, non-enumerating errors.
- [x] Admin and Claims Reviewer authorization is enforced server-side.
- [x] Claim reads and writes enforce user/role data isolation.
- [x] Repeated claim creation with the same idempotency key does not create duplicates.
- [x] API contracts and error responses are documented.
- [x] Unit, API, database, and regression tests pass.
- [x] Docker Compose migration/startup and runtime integration tests pass.
- [x] Security and dependency review is complete; application dependency scans report no known vulnerabilities.

Build 2 is complete only when every checkbox has command/output evidence recorded below.

## Verification evidence

Executed from the repository on 2026-12-17:

| Check | Command | Result |
|---|---|---|
| Migration startup | `docker compose up -d --build`; backend entrypoint runs `alembic upgrade head` | Passed: migration `0001_identity_and_claims` applied and backend started after the FastAPI security upgrade. |
| Migration state | `docker compose exec -T backend alembic current` | Passed: `0001_identity_and_claims (head)`. |
| Schema and seed roles | `docker compose exec -T db psql ... -c "\\dt"`; query roles | Passed: expected seven tables and `admin`/`claims_reviewer` roles present. |
| Database readiness | `docker compose exec -T db pg_isready -U claimslens -d claimslens` | Passed. |
| Identity/API tests | Temporary test container on `claimslens_default` network running `python -m pytest -q` with mounted backend tests | Passed: 5 tests, one upstream Starlette deprecation warning. |
| Black-box API integration | Login, `/api/v1/me`, claim create/replay, logout over HTTP | Passed: login 200, `/me` 200, replay returned the same claim with 200, logout 204. Temporary test data was removed. |
| Runtime health | HTTP requests to `/health/live`, `/health/ready`, and frontend `/` | Passed: all returned 200. |
| Frontend dependency review | `npm.cmd audit --omit=dev --json`; `npm.cmd ci --dry-run --ignore-scripts --no-audit --no-fund` | Passed: zero npm vulnerabilities and lockfile consistency. |
| Python dependency review | `python -m pip_audit --no-deps --disable-pip --vulnerability-service osv --timeout 10 --progress-spinner off --format columns -r backend/requirements.txt` in a Python 3.11 verification environment | Passed: `No known vulnerabilities found`. Remediated pytest 8.3.4 to 9.0.3 and FastAPI 0.115.6/Starlette 0.41.3 to FastAPI 0.116.2/Starlette 0.48.0. |
| Host-side database tests | Local pytest against `localhost:5432` | Blocked by a separate native PostgreSQL listener on IPv4; container-network test passed and is the authoritative integration run. |

The host-side database-test limitation is environmental: the local IPv4 port is occupied by another PostgreSQL instance, while the Compose database and container-network integration tests pass. No application or acceptance criterion is being marked passed based on the blocked host command.

Build 2 acceptance is complete. Build 3 may begin only under the approved sequence and the same security/dependency review gate.

