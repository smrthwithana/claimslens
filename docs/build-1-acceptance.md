# Build 1 — Foundation acceptance criteria

- [x] Repository structure established.
- [x] Centralized environment configuration documented with `.env.example`.
- [x] Frontend and backend skeletons created.
- [x] Docker Compose defines frontend, backend, and PostgreSQL/pgvector only.
- [x] Backend exposes live and ready health endpoints.
- [x] Frontend renders a truthful foundation status page.
- [x] No claim, AI, authentication, or fake-success behavior introduced.
- [x] Frontend dependencies resolve from the manifest and lockfile.
- [x] Frontend production build passes after security upgrade to Next.js 16.5.2.
- [x] Backend unit/integration health tests pass.
- [x] Backend runtime health endpoints return HTTP 200.
- [x] Build security and dependency review completed with zero npm audit findings.
- [x] Docker Compose startup verified locally with Docker Desktop 4.103.0 / Engine 29.10.2.

## Verification evidence

Executed from the repository on 2026-12-16:

| Check | Command | Result |
|---|---|---|
| Initial Docker availability check | `Get-Command docker`; inspect standard Docker Desktop paths; `Get-Service com.docker.service` | Initially failed: command, executable, and service were absent. Host virtualization was available (`HyperVisorPresent=True`, `vmcompute` running). |
| Docker installation attempt | `winget install --id Docker.DockerDesktop --exact --accept-source-agreements --accept-package-agreements` | Blocked: winget found Docker Desktop 4.103.0 and began downloading, but produced no installer process or files after several minutes; command exited 1 when stopped. No Docker installation or service was created. |
| Docker installation and engine | Official Docker installer, then `docker info` | Passed: Docker Desktop installed; Engine 29.10.2 became ready on the `desktop-linux` context. |
| Compose build/startup | `docker compose up -d --build` | Passed: pgvector database, FastAPI backend, and Next.js frontend images built and containers started. Final rebuild uses lockfile-based `npm ci` and Docker ignore files. |
| Compose service status | `docker compose ps` | Passed: backend and frontend are up; database is healthy. |
| Compose configuration | `docker compose config --quiet` | Passed after aligning the local database URL and password defaults. |
| Database runtime | `docker compose exec -T db pg_isready -U claimslens -d claimslens` | Passed: PostgreSQL accepting connections. |
| Container API integration | HTTP requests to `http://127.0.0.1:8000/health/live` and `/health/ready` | Passed: both returned HTTP 200 with expected JSON. |
| Container frontend integration | HTTP request to `http://127.0.0.1:3000` | Passed: HTTP 200 and response contains `ClaimLens AI`. |
| Backend tests in production image | `docker compose exec -T backend python -m pytest -q` | Not applicable to the production image: it intentionally copies `app/` only, so no tests are packaged. Local Python 3.11 test run remains the test execution gate and passed 2 tests. |
| npm registry | `npm.cmd ping --loglevel verbose` | Passed: registry returned HTTP 200/PONG. |
| Dependency tree | `npm.cmd ls --depth=0` and `npm.cmd ls next postcss sharp --all` | Passed: declared dependencies resolve with `next@16.5.2`, `postcss@8.5.23`, and `sharp@0.35.6`; no extraneous/invalid packages. |
| Lockfile consistency | `npm.cmd ci --dry-run --ignore-scripts --no-audit --no-fund` | Passed. `frontend/package-lock.json` is consistent with `frontend/package.json`. |
| Frontend production build | `npm.cmd run build` | Passed under Next.js 16.5.2: compiled, type-checked, generated static pages, and finalized traces. |
| Backend dependencies | `py -3.11 -m venv ...; pip install -r requirements.txt` | Passed under Python 3.11. The default Python 3.14 cannot install pinned `psycopg[binary]==3.2.3`. |
| Backend tests | `python -m pytest -q` in the temporary Python 3.11 environment | Passed: 2 tests. One upstream Starlette deprecation warning. |
| Backend runtime | `python -m uvicorn app.main:app ...`; request `/health/live` and `/health/ready` | Passed: both returned HTTP 200 with expected JSON. |
| Dependency security audit | `npm.cmd audit --omit=dev --json` | Passed: 0 critical, 0 high, 0 moderate, 0 low. The original findings were traced to direct `next@15.1.3` and transitive `postcss@8.4.31`/`sharp@0.33.5`; upgrading to `next@16.5.2` resolved them to `postcss@8.5.23`/`sharp@0.35.6`. |

## Remaining blockers

No Build 1 blockers remain.

Build 1 acceptance is complete. Build 2 may begin only as a separate, incremental build with its own acceptance criteria.
