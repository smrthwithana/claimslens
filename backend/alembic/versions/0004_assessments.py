"""claim assessments and evidence links"""
from alembic import op

revision = "0004_assessments"
down_revision = "0003_document_chunks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE assessments (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            claim_id UUID NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
            requested_by_user_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
            status VARCHAR(32) NOT NULL DEFAULT 'pending',
            request_idempotency_key VARCHAR(255) NOT NULL,
            provider_id VARCHAR(128) NOT NULL,
            prompt_version VARCHAR(128) NOT NULL,
            uncertainty DOUBLE PRECISION NOT NULL CHECK (uncertainty >= 0 AND uncertainty <= 1),
            result_json JSONB NOT NULL DEFAULT '{}'::jsonb,
            failure_reason TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT assessments_status_allowed CHECK (status IN ('pending', 'completed', 'failed')),
            CONSTRAINT uq_assessments_request UNIQUE (claim_id, requested_by_user_id, request_idempotency_key)
        )
    """)
    op.execute("CREATE INDEX ix_assessments_claim_id ON assessments(claim_id)")
    op.execute("CREATE INDEX ix_assessments_requested_by_user_id ON assessments(requested_by_user_id)")
    op.execute("CREATE INDEX ix_assessments_status ON assessments(status)")
    op.execute("""
        CREATE TABLE assessment_evidence (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            assessment_id UUID NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
            document_chunk_id UUID NOT NULL REFERENCES document_chunks(id) ON DELETE RESTRICT,
            rank INTEGER NOT NULL CHECK (rank > 0),
            similarity_score DOUBLE PRECISION NOT NULL,
            citation_label VARCHAR(255) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT uq_assessment_evidence_chunk UNIQUE (assessment_id, document_chunk_id)
        )
    """)
    op.execute("CREATE INDEX ix_assessment_evidence_assessment_id ON assessment_evidence(assessment_id)")
    op.execute("CREATE INDEX ix_assessment_evidence_document_chunk_id ON assessment_evidence(document_chunk_id)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS assessment_evidence")
    op.execute("DROP TABLE IF EXISTS assessments")
