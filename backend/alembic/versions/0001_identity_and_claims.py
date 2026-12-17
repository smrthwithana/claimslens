"""identity and claims foundation"""
from alembic import op

revision = "0001_identity_and_claims"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("""
        CREATE TABLE users (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            email VARCHAR(320) NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            is_active BOOLEAN NOT NULL DEFAULT TRUE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE roles (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            name VARCHAR(64) NOT NULL UNIQUE,
            CONSTRAINT roles_name_allowed CHECK (name IN ('admin', 'claims_reviewer'))
        )
    """)
    op.execute("""
        CREATE TABLE user_roles (
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            role_id UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
            PRIMARY KEY (user_id, role_id)
        )
    """)
    op.execute("""
        CREATE TABLE sessions (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            token_hash VARCHAR(64) NOT NULL UNIQUE,
            expires_at TIMESTAMPTZ NOT NULL,
            revoked_at TIMESTAMPTZ,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX ix_sessions_user_id ON sessions(user_id)")
    op.execute("CREATE INDEX ix_sessions_expires_at ON sessions(expires_at)")
    op.execute("""
        CREATE TABLE claims (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            claim_number VARCHAR(128) NOT NULL UNIQUE,
            owner_user_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
            idempotency_key VARCHAR(255) NOT NULL,
            status VARCHAR(32) NOT NULL DEFAULT 'draft',
            version INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT claims_status_allowed CHECK (status IN ('draft', 'processing', 'ready', 'closed')),
            CONSTRAINT claims_version_positive CHECK (version > 0),
            CONSTRAINT uq_claim_owner_idempotency UNIQUE (owner_user_id, idempotency_key)
        )
    """)
    op.execute("CREATE INDEX ix_claims_owner_user_id ON claims(owner_user_id)")
    op.execute("""
        CREATE TABLE audit_events (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            actor_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
            action VARCHAR(128) NOT NULL,
            entity_type VARCHAR(64) NOT NULL,
            entity_id VARCHAR(128),
            request_id VARCHAR(128),
            metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX ix_audit_events_actor_user_id ON audit_events(actor_user_id)")
    op.execute("CREATE INDEX ix_audit_events_action ON audit_events(action)")
    op.execute("CREATE INDEX ix_audit_events_request_id ON audit_events(request_id)")
    op.execute("INSERT INTO roles (name) VALUES ('admin'), ('claims_reviewer')")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS audit_events")
    op.execute("DROP TABLE IF EXISTS claims")
    op.execute("DROP TABLE IF EXISTS sessions")
    op.execute("DROP TABLE IF EXISTS user_roles")
    op.execute("DROP TABLE IF EXISTS roles")
    op.execute("DROP TABLE IF EXISTS users")

