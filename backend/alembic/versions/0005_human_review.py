"""human review decisions and claim states"""
from alembic import op

revision = "0005_human_review"
down_revision = "0004_assessments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE claims DROP CONSTRAINT IF EXISTS claims_status_allowed")
    op.execute("ALTER TABLE claims ADD CONSTRAINT claims_status_allowed CHECK (status IN ('draft', 'processing', 'ready', 'closed', 'approved', 'rejected', 'needs_more_evidence'))")
    op.execute("""
        CREATE TABLE review_decisions (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            assessment_id UUID NOT NULL REFERENCES assessments(id) ON DELETE CASCADE,
            reviewer_user_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
            decision VARCHAR(64) NOT NULL,
            rationale TEXT NOT NULL,
            idempotency_key VARCHAR(255) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
            CONSTRAINT review_decisions_allowed CHECK (decision IN ('approve_claim', 'reject_claim', 'request_more_evidence')),
            CONSTRAINT uq_review_decisions_assessment UNIQUE (assessment_id),
            CONSTRAINT uq_review_decisions_reviewer_idempotency UNIQUE (reviewer_user_id, idempotency_key)
        )
    """)
    op.execute("CREATE INDEX ix_review_decisions_assessment_id ON review_decisions(assessment_id)")
    op.execute("CREATE INDEX ix_review_decisions_reviewer_user_id ON review_decisions(reviewer_user_id)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS review_decisions")
    op.execute("ALTER TABLE claims DROP CONSTRAINT IF EXISTS claims_status_allowed")
    op.execute("ALTER TABLE claims ADD CONSTRAINT claims_status_allowed CHECK (status IN ('draft', 'processing', 'ready', 'closed'))")
