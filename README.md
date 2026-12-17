# ClaimLens AI

ClaimLens AI analyses claim documents and provides evidence-backed recommendations for human claims reviewers. It never autonomously approves or rejects claims.

## Development status

Build 1 — Foundation is in progress. See [the architecture baseline](docs/architecture.md) and [Build 1 acceptance criteria](docs/build-1-acceptance.md).

## Local development

Prerequisites:

- Docker Desktop with Docker Compose
- Git
- Python 3.11 for non-container backend development and tests

Setup:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Then open `http://localhost:3000`. Backend liveness is available at `http://localhost:8000/health/live` and readiness at `http://localhost:8000/health/ready`.

Stop the stack with `docker compose down`. Database data is stored in the named `postgres_data` volume.

The initial supported Python runtime is 3.11. This is pinned by the backend Docker image and is the tested local runtime because the pinned psycopg binary dependency does not currently install under Python 3.14.

To create a local Admin account after the stack is running, provide the credentials only for the command invocation:

```powershell
docker compose exec -e BOOTSTRAP_ADMIN_EMAIL=admin@example.com -e BOOTSTRAP_ADMIN_PASSWORD='use-a-local-password-of-12-or-more-characters' backend python -m app.bootstrap_admin
```

## Engineering standards

The project Constitution is represented by the documents in `docs/`. Every build must pass its acceptance criteria and tests before the next build begins.

